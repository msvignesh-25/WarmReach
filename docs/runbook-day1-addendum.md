# Runbook addendum — Day 1 environment checkpoint

**Date:** 17 December 2026

This addendum supplements `docs/runbook.md`; it does not replace the original four-day plan or AWS account/billing safety instructions.

## Member 1's actual environment report

- Git: `2.56.1.windows.2`
- Python: `3.12.10`
- Docker CLI: `29.10.1`, build `c48360f`
- Node.js: `node: command not found`
- npm: `npm: command not found`
- AWS CLI: `aws: command not found`

These results apply only to Member 1's laptop. All members must verify their own tools.

## Git fetch clarification

`git fetch origin main` with output `main -> FETCH_HEAD` confirms the remote branch was fetched. It does not establish the number of commits and does not push changes.

Use:

```bash
git rev-list --count origin/main
git log --oneline --decorate origin/main
```

A count of `1` means remote `main` currently has one reachable commit.

## Required follow-up

- Member 1: verify pip, create `.venv`, and proceed with local Python backend after API agreement.
- Member 2: install current Node.js LTS from https://nodejs.org/en/download and verify `node --version` and `npm --version`.
- Deployment operator: install AWS CLI v2 from https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html before CLI deployment. This is not a blocker for local Day 1 work.
- Docker user: run `docker run --rm hello-world` to verify the daemon, not just the CLI.
- All members: agree on `docs/api-contract.md` before implementing incompatible request/response formats.

Never create root access keys, put AWS credentials in source code, or commit `.env` files.
