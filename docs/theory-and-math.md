# Theory & Mathematical Model

This document specifies the mathematical and algorithmic foundations of Token Router: priority scoring, dual-unit cost estimation with online calibration, dependency-aware greedy scheduling, and bounded convergence for retries and handoffs.

---

## 1. Multi-Factor Priority Scoring

Each task $t$ is evaluated on four integer dimensions $C, B, X, R \in \{1, 2, 3, 4, 5\}$:

| Symbol | Factor | Weight | Meaning |
| --- | --- | --- | --- |
| $C$ | Criticality | $w_C = 0.4$ | Severity of project breakage if implemented incorrectly |
| $B$ | Blast radius | $w_B = 0.3$ | Downstream fan-out (how many tasks/modules depend on $t$) |
| $X$ | Complexity | $w_X = 0.2$ | Reasoning depth, algorithmic subtlety, or edge-case density |
| $R$ | Irreversibility | $w_R = 0.1$ | Cost of migrating/refactoring $t$ later (schemas, public contracts) |

### Composite Score & Band Mapping

$$S(t) = 0.4\,C(t) + 0.3\,B(t) + 0.2\,X(t) + 0.1\,R(t) \in [1.0, 5.0]$$

$$\text{Priority}(t) = \begin{cases} \text{P0} & \text{if } S(t) \ge 4.0 \\ \text{P1} & \text{if } 3.0 \le S(t) < 4.0 \\ \text{P2} & \text{if } 2.0 \le S(t) < 3.0 \\ \text{P3} & \text{if } S(t) < 2.0 \end{cases}$$

If `task.priority_override` is set by the developer, the override fixes the band while preserving $S(t)$ for intra-band ordering.

---

## 2. Dual-Unit Cost & Budget Model

Free-tier coding tools meter usage in incompatible units (`tokens`, `requests`, or `credits`). Token Router tracks **both** dimensions explicitly so scheduling never divides apples by oranges.

### 2.1 Task Cost Estimate

For task $t$ assigned to candidate model $m$:

$$\widehat{T}(t, m) = \big(\text{ctx}_{\text{in}}(t) + \text{out}_{\text{exp}}(t)\big) \cdot \big(1 + r_{\text{exp}}(t)\big) \cdot k_m$$

$$\widehat{Q}(t, m) = \text{est\_requests}(t) \cdot \big(1 + r_{\text{exp}}(t)\big)$$

where:
- $\text{ctx}_{\text{in}}(t)$ depends on the priority tier's context level (`full`, `slice`, `minimal`, `single`) plus `.tr/repo-map.md` and `.tr/contract.yaml`.
- $r_{\text{exp}}(t) \ge 0$ is the expected retry overhead prior to execution (default $0.15$ for `P0`/`P1`, $0.05$ for `P2`/`P3`).
- $k_m > 0$ is model $m$'s empirical calibration factor (initialized to $1.0$).

### 2.2 Usable Quota & Stop Share

Let $Q_m^{\text{raw}}$ be the stated remaining quota of model $m$ in its native unit $u_m \in \{\text{tokens}, \text{requests}, \text{credits}\}$, let $\alpha = \text{safety\_margin\_pct}/100$ (default $0.20$), and let $P_m$ be the sum of already-scheduled tasks assigned to $m$ (in $u_m$):

$$Q_m^{\text{usable}} = \max\!\Big(0,\; \lfloor Q_m^{\text{raw}} \cdot (1 - \alpha) \rfloor - P_m\Big)$$

To compare token-denominated tasks against request/credit-denominated models, every `QuotaSpec` carries a conversion constant $\tau_m = \text{tokens\_per\_unit}$ (default $15{,}000$ tokens/request). Thus:

$$\text{cost}_{u_m}(t, m) = \begin{cases} \widehat{T}(t, m) & \text{if } u_m = \text{tokens} \\ \max\!\big(\widehat{Q}(t, m),\; \lceil \widehat{T}(t, m) / \tau_m \rceil\big) & \text{if } u_m \in \{\text{requests}, \text{credits}\} \end{cases}$$

A model $m$ can accept task $t$ only if $\text{cost}_{u_m}(t, m) \le Q_m^{\text{usable}}$.

At runtime, let $\sigma = \text{stop\_at\_quota\_share\_pct}/100$ (default $0.80$). When cumulative logged consumption on $m$ reaches $\sigma \cdot Q_m^{\text{raw}}$, `tr run` completes the current atomic commit, writes `HANDOFF.md`, and routes subsequent tasks to the next eligible model.

### 2.3 Online Calibration of $k_m$

After each completed attempt for $(t, m)$ with logged actual tokens $T_{\text{act}} > 0$ and uncalibrated baseline estimate $\widehat{T}_0(t) > 0$, we compute the observed ratio:

$$r_{\text{obs}} = \text{clamp}\!\left(\frac{T_{\text{act}}}{\widehat{T}_0(t)},\; 0.4,\; 2.5\right)$$

and update $k_m$ via an exponential moving average (EMA) with smoothing factor $\lambda = 0.3$:

$$k_m^{(n+1)} = (1 - \lambda)\, k_m^{(n)} + \lambda\, r_{\text{obs}}$$

Clamping $r_{\text{obs}} \in [0.4, 2.5]$ prevents a single pathological retry or giant prompt from destabilizing forecasts for future tasks.

---

## 3. Dependency-Aware Greedy Scheduling Algorithm

Let $G = (V, E)$ be the task DAG where $(u \to v) \in E$ means $v$ depends on $u$ (`u in v.depends_on`).

### 3.1 Eligibility Filter

Model $m$ is eligible for task $t$ if and only if all hold:
1. **Mode Gate:** $m.\text{tier} = \text{free}$ if $\text{policy.default} = \text{free\_only}$, or paid usage has recorded approval.
2. **Role Lock (`never`):** $m \notin \text{never}[k]$ for $k \in \{t.\text{area}\} \cup t.\text{tags} \cup \{t.\text{priority}\}$.
3. **Privacy Rule:** $\neg\big((t.\text{priority} = \text{P0} \lor t.\text{privacy\_sensitive}) \land m.\text{data\_policy} = \text{may\_train}\big)$.
4. **Context Fit:** $\text{ctx}_{\text{in}}(t) \le m.\text{context\_tokens}$.
5. **Task Size Cap:** $t.\text{est\_tokens} \le \text{policy.planner.max\_task\_tokens}$ (enforced earlier by `tr plan`).

### 3.2 Candidate Ranking & Reset-Window Policy

```text
1. Validate G is acyclic (raise explicit cycle error if in-degree loop fails).
2. Initialize ready max-heap H with all v in V where in_degree(v) == 0,
   ordered by: (-priority_rank(v), -S(v), v.id).
3. While H is non-empty:
   a. Pop highest-priority ready task t.
   b. Filter roster to eligible models E(t).
   c. Partition E(t) into:
        F(t) = { m in E(t) : cost_{u_m}(t, m) <= Q_m^usable }
   d. If F(t) is non-empty:
        Score each m in F(t) by:
          (is_preferred(t, m), strength_overlap(t, m), tier_alignment(t, m), equivalent_usable_tokens(m))
        Select m* = argmax, assign t -> m*, deduct cost_{u_{m*}}(t, m*) from Q_{m*}^usable.
      Else (no model in E(t) has enough usable quota):
        If any m in E(t) has reset_class(m) == "short" (hourly / 5h):
          Mark slot action = "wait_reset" for shortest-resetting m, reset usable view after wait.
        Else (all eligible models are "long" resets: daily / weekly / monthly):
          Mark slot action = "blocked" and surface escalation/paid-plan option to developer.
   e. Decrement in_degree of neighbors w of t; push newly ready nodes onto H.
```

**Time Complexity:** For $|V|$ tasks, $|E|$ dependency edges, and $|M|$ roster models, topological heap traversal plus per-task candidate scoring runs in:

$$\mathcal{O}\!\big(|V| + |E| + |V| \log |V| + |V| \cdot |M|\big)$$

which executes in $< 1\text{ ms}$ for typical project plans ($|V| \le 100, |M| \le 20$).

---

## 4. Bounded Convergence Guarantee

AI refinement loops can degrade code quality and waste quota if unbounded. Token Router enforces two orthogonal caps per task $t$:

- `fix_rounds(t) <= max_fix_rounds` (default $3$): same-model retries when a local verification gate fails.
- `handoff_count(t) <= max_handoff_retries` (default $2$): cross-model handoffs or escalations after quota cutoff or exhausted fix rounds.

**Theorem (Guaranteed Termination):** Every execution of `tr run` on an acyclic task graph $G=(V,E)$ terminates in at most:

$$|V| \cdot (\text{max\_handoff\_retries} + 1) \cdot (\text{max\_fix\_rounds} + 1)$$

dispatch attempts. On default settings ($2$ handoffs, $3$ fix rounds), no task can ever exceed $3 \times 4 = 12$ attempts before either passing all gates (`completed`) or halting cleanly with full diff and error diagnostics (`blocked`) for human intervention.
