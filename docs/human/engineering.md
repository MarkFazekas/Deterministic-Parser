# Engineering requirements

The owner's rules for how the project is built, condensed from the kickoff brief of 2026-12-27 and later decisions.

## Quality

- Quality comes first. Never trade quality or usability for usage quota; stopping and resuming later is fine.
- Anything worth keeping must not live in `/tmp`, because a WSL restart clears it.
- Code quality standards are very high.

## Language

- Code, documentation, issues and commits are in English.
- Conversation with the owner is in Hungarian.

## Architecture

- Business logic is separate from the UI. Everything the backend does works from a CLI and from a UI.
- The input is too complex for command-line flags, so the CLI takes a JSON input file. The owner has Pydantic in mind, with Zod on the frontend side.
- UI, CLI and later MCP must get the same answer for the same JSON input.

## Tooling

- Python is managed with uv, on any version from 3.11 to 3.14.
- TypeScript is managed with Nx.
- Python lint: the complete ruff and flake8 configuration plus mypy from [ApplicantFilterSystemO](https://github.com/MarkFazekas/ApplicantFilterSystemO/tree/main/manager_backend), adapted to this project. Ruff does not cover every flake8 plugin, so both stay.
- TypeScript lint: from [Gen-AI-Architect-Playbook](https://github.com/MarkFazekas/Gen-AI-Architect-Playbook).
- When references disagree, ApplicantFilterSystemO wins over Gen-AI-Architect-Playbook.

## Tests

- The backend, the frontend and the core all have tests.
- Prefer regression and flow tests over a large number of unit tests.
- UI and backend end-to-end flows are split so that they can run in parallel later.

## Git and CI

- Conventional Commits. No Claude co-author or other attribution lines in commits.
- Never work directly on `main`. Use a branch and a pull request, reviewed by a sub-agent before merge.
- `main` is protected: pull request, signed commits and passing status checks are required.
- Local rebase is fine. Never force push.
- Pushes to `main` build. What exactly gets built is decided during development.
- Release only when relevant code (UI app, deployed app) changed. Pull requests never release.
- Check the CI runs again a few minutes after a merge. Waiting for CI must not block other work.
- Local lint, type checks and tests run in parallel where that brings a real gain.
- Prefer GitHub CI over local memory and CPU.

## Sub-agents

- Work is done in sub-agents, to save the main session's context. The main session coordinates.
- Run as many as bring a real speed-up without hurting quality. Do not parallelise when coordination, conflicts or merges cost more than they save.
- Use Sonnet or Haiku only where quality does not suffer. Sub-agents may start cheaper ones on the same condition.
- Side questions go to a sub-agent so the main thread keeps moving.

## Documentation

- Documentation lives in `docs/`, with human input and AI output in separate folders.
- Keep what is useful later. Do not write a history book.
- Diagrams are made with draw.io and stored as SVG.
- Issues, specs and tickets live in GitHub Issues, with the default triage labels.
- The project follows the [mattpocock skills](https://github.com/mattpocock/skills) workflow, with `AGENTS.md` as the agent entry point.
