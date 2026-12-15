# Contributing to Token Router

Thank you for contributing to Token Router! We follow a phase-gated, test-first engineering process.

## Core Principles

1. **Theory & Spec Before Code:** Architectural or scheduling changes should update the relevant specification in `docs/` (and add an ADR in `docs/decisions/` for structural decisions) before modifying runtime code.
2. **Test With Fake Agents First:** Scheduler, handoff, and gate logic must be covered in `tests/` using `FakeAdapter` or deterministic fixtures—never require live paid or external quota to run `pytest`.
3. **Zero Silent Assumptions:** Keep configuration declarative (`roster.yaml`, `policy.yaml`) and fail early with explicit Pydantic validation errors.
4. **Non-Evasion & ToS Compliance:** Never add features that rotate accounts/keys, spoof clients, or bypass vendor rate limits.

## Development Workflow

```powershell
# Setup
uv venv .venv --python 3.13
uv pip install --python .\.venv\Scripts\python.exe -e ".[dev]"

# Checks (must pass before opening a PR)
.\.venv\Scripts\ruff.exe check src tests
.\.venv\Scripts\pytest.exe -v
```

## Branch & Commit Conventions

- Work on focused branches (e.g., `feat/phase-1b-scheduler`, `docs/adr-0006`).
- Keep commits atomic and descriptive (`feat:`, `fix:`, `docs:`, `test:`, `chore:`).
- Ensure every PR fills out `.github/pull_request_template.md` and passes CI on Python 3.12 and 3.13.
