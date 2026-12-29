# Engineering requirements

The owner's rules for how the project is built, condensed from the kickoff brief of 2026-12-27 and later decisions.

## Quality

- Quality comes first. Never trade quality or usability for usage quota; stopping and resuming later is fine.
- Anything worth keeping must not live in `/tmp`, because a WSL restart clears it.
- Code quality standards are very high.

## Language

- Code, documentation, issues and commits are in English.
- Wordings in other languages stand in `.po` files; the code has only English.
- Hungarian text stands only in these files, and there only labels, titles and fixed sentences that the program behind a layout prints. It stands nowhere else, neither in sample data and templates nor in tests, documentation and commits.
- Conversation with the owner is in Hungarian.

## Architecture

- Business logic is separate from the UI. Everything the backend does works from a CLI and from a UI.
- The generator's input is too complex for command-line flags, so its CLI takes a JSON input file.
- UI, CLI and later MCP must get the same answer for the same input: JSON for the generator, a PDF for the parser.
- The generator and the parser share no model and no generated code, and no parser test reads generator files. The generator validates with Zod, the parser with Pydantic. See [ADR 0001](../adr/0001-generator-and-parser-are-independent.md).
- Each generator template owns its input schema (Zod), calculation (TypeScript), HTML + CSS and Angular UI page. See [ADR 0002](../adr/0002-each-template-owns-its-whole-stack.md).
- The input schema, calculation and HTML do not depend on Angular, because the CLI uses them too.
- Template HTML contains no JavaScript. The core calculates first, then fills in finished values.
- The shared UI is only the shell: template picker, JSON save and load, PDF button. Extract other common code only where the repetition is real.

## Tooling

- Python is managed with uv, on version 3.14.
- TypeScript is managed with Nx. The UI uses Angular 22 and Angular Material.
- TypeScript tests use Vitest, Playwright and axe.
- Python lint: the complete ruff and flake8 configuration plus mypy from [ApplicantFilterSystemO](https://github.com/MarkFazekas/ApplicantFilterSystemO/tree/main/manager_backend), adapted to this project. Ruff does not cover every flake8 plugin, so both stay.
- TypeScript lint: from [Gen-AI-Architect-Playbook](https://github.com/MarkFazekas/Gen-AI-Architect-Playbook). Its bans on hex colours and `!important` do not apply to invoice templates.
- When references disagree, ApplicantFilterSystemO wins over Gen-AI-Architect-Playbook.

## Tests

- The backend, the frontend and the core all have tests.
- Coverage is at least 95% for statements, branches, functions and lines, with all tests counted.
- Regression and flow tests matter most. More unit tests are fine.
- UI and backend end-to-end flows are split so that they can run in parallel later.

## Git and CI

- Conventional Commits. No Claude co-author or other attribution lines in commits.
- Commit and pull request titles end with the GitHub issue number, for example `feat(wise-web): add discount field - #12`. `docs` titles may leave it out.
- One pull request per ticket.
- Never work directly on `main`. Use a branch and a pull request, reviewed by a sub-agent before merge.
- `main` is protected: pull request, signed commits and passing status checks are required.
- Local rebase is fine. Never force push.
- Pushes to `main` build. What exactly gets built is decided during development.
- Release only when relevant code (UI app, deployed app) changed. Pull requests never release.
- Check the CI runs again a few minutes after a merge. Waiting for CI must not block other work.
- Local lint, type checks and tests run in parallel where that brings a real gain.
- Prefer GitHub CI over local memory and CPU. The full test suite runs in CI. Before a push, only the lint, types and unit tests of the changed project and the privacy check run locally.
- CI runs only what a pull request can affect, and everything on `main`.
- The UI is published on GitHub Pages during development and on Cloudflare Pages in the end.

## Sub-agents

- Work is done in sub-agents, to save the main session's context. The main session coordinates.
- Run as many as bring a real speed-up without hurting quality. Do not parallelise when coordination, conflicts or merges cost more than they save. At most 2 or 3 sub-agents implement at the same time.
- Use Sonnet or Haiku only where quality does not suffer. Sub-agents may start cheaper ones on the same condition.
- Side questions go to a sub-agent so the main thread keeps moving.

## Documentation

- Documentation lives in `docs/`, with human input and AI output in separate folders.
- Keep what is useful later. Do not write a history book.
- Diagrams are made with draw.io and stored as SVG.
- Issues, specs and tickets live in GitHub Issues, with the default triage labels.
- Decisions that are hard to reverse become ADRs in `docs/adr/`. Useful research stays in `docs/ai/research/`.
- The project follows the [mattpocock skills](https://github.com/mattpocock/skills) workflow, with `AGENTS.md` as the agent entry point.

## Licence

- The repository is proprietary, all rights reserved, because the owner may sell the project later. The text is in [LICENSE](../../LICENSE).
