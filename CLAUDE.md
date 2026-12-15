# SkinWise: rules for AI sessions

SkinWise is an AI skincare agent. Safety comes first: fixed rules decide red flags, age limits and "see a dermatologist", not the model's opinion.

## Workflow (Build Playbook)

- Follow the phases in order: 0 Setup, 1 Discover, 2 Design, 3 Decide + approve (gate), 4 Slice + plan, 5 Dockerize, 6 Build test-first, 7 Review, 8 Verify in Docker, 9 Run + E2E in Docker, 10 Docs + close.
- **No code before the owner approves the plan.** Tests count as code. Docs are fine before approval.
- Ask before starting any coding, even after approval.
- Small, surgical slices. Touch only the files the slice doc lists.
- Tests first, error cases first (red, green, refactor).
- Docs are part of done: plans, decisions and results live in `docs/architecture/`.

## Hard rules

- **Never commit or push.** The developer reviews the diff and commits.
- Everything runs in Docker from slice 1. Tests run in a container, not on the host.
- Deployment is out of scope. Do not touch cloud resources.
- No secrets in code, docs, images or chat. Use `.env` (git-ignored) and `.env.example`.
- Medical safety: never present output as diagnosis. Red-flag symptoms (swelling of face or lips, trouble breathing, fast-spreading rash, eye injury) always route to emergency or dermatologist screens.
- Say what failed and what was skipped. Paste real command output; never report a skipped step as done.
- Verify review feedback before applying it.

## Style of work

- Follow the Karpathy guidelines: think before coding, simplest solution, surgical changes, define success criteria and verify.
- Prefer ECC / superpowers skills when installed (see the Build Playbook for which skill per phase).
- Short answers in chat, detail in files.
- End each piece of work with a short report: every repo and folder touched (code and docs) and every one not touched.
- Repeat the open-items list at the end of every planning step.

## Where things are

- Docs index: `docs/architecture/README.md`
- Coding standards: `docs/architecture/13-coding-standards.md`
- Feature folders: `docs/architecture/NN-feature-name/` (1-discovery, 2-design, 3-decisions, 4-build, 5-results)

## Environment

- Windows 11 with Docker Desktop on the WSL2 backend (Ubuntu-22.04).
- The repo lives in `C:\Users\Masum\Desktop\SkinWise` (owner's decision, 2026-12-15). Work only there. The old WSL copy `~/projects/skinwise` is stale: do not use it.
- `make` commands run inside Ubuntu/WSL from `/mnt/c/Users/Masum/Desktop/SkinWise` (slower than the WSL disk, but tested: `make test` and `make e2e` pass there).
