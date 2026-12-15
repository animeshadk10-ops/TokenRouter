# ADR 0004: First-Class `manual_paste` Adapter for Interactive-Only TUI Tools

- **Status:** Accepted
- **Date:** 2026-12-15

## Context
Phase 0 investigation showed that `freebuff` operates strictly as an ad-supported interactive TUI without headless flags (`-p`, `--json`, etc.). Automating interactive TUIs via fragile PTY keystroke injection risks hangs and potential Terms-of-Service friction.

## Decision
Support `run: manual` (`manual_paste` adapter) as a first-class execution mode alongside `cli` (`cli_headless`) and `fake`. When selected, Token Router renders a complete bounded prompt to `.tr/prompts/T-xxx.md`, displays paste instructions, waits for user completion confirmation, and then runs the exact same Git diff capture, `HANDOFF.md`, and verification gates.

## Alternatives Considered
- **PTY/expect automation:** Brittle across terminal updates and Windows ConPTY quirks, and conflicts with ad-supported interactive flows.

## Consequences
- Users can still leverage interactive-only free tiers inside the Token Router schedule without sacrificing safety gates or handoff tracking.
