# Handoff: task T-014 (Backend auth routes)
From: opencode  |  To: antigravity  |  Priority: P0  |  Branch: tr/T-014-auth-routes  |  WIP Commit: a1b2c3d

## Done
- User schema and Alembic migration committed (`a1b2c3d`)
- `POST /api/v1/auth/login` passes `.tr/contract.yaml` seam test

## Decisions
- JWT access token uses 15-minute expiry; frontend handles silent refresh

## Constraints
- Do not alter `/api/v1/auth/login` response fields (`access_token`, `token_type`, `expires_in`)

## In Progress
- `POST /api/v1/auth/register`: Pydantic request validation written; route handler pending

## Open Questions
- Rate limiting: per-IP vs. per-account window (see `AGENTS.md` / `policy.yaml`)

## Next
1. Finish `/api/v1/auth/register` handler on branch `tr/T-014-auth-routes`
2. Run unit & seam contract checks (`pytest -k auth`)
3. Linked raw log: `.tr/logs/T-014-attempt-1.log`
