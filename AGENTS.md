# Deterministic Parser

Parses born-digital PDFs into structured data with a library of versioned schemas. A separate generator makes PDF documents of any type, invoices first, for real use and as test data for the parser. The product contains no AI.

The generator is TypeScript and the parser is Python in a uv workspace; Nx runs the checks of both. `README.md` has the setup, the commands and the layout. Lint only through Nx, never with plain `eslint`.

## Read first

- `docs/human/product.md`: what is being built and in what order.
- `docs/human/engineering.md`: quality, tooling, git, CI and sub-agent rules. They are binding.
- `GLOSSARY.md`: the project's vocabulary. "Schema" alone always means the parser's; the generator has an "input schema".
- `docs/adr/`: decisions that are hard to reverse.
- `docs/ai/`: research and proposals. Not binding until the owner accepts them.
- `private/kickoff-brief.hu.md`: the owner's original brief, verbatim and in Hungarian. It exists only on the owner's machine. Read it when the condensed requirements leave the intent unclear.

## Always

- If you are the main session: delegate research, implementation and review to sub-agents, coordinate them, and keep your own context small. If you are a sub-agent: do the assigned work yourself.
- Talk to the owner in Hungarian. Write everything in the repository in English, including sample data. Only `.po` files have wordings in other languages, also Hungarian ones.
- Never commit a real invoice, personal data, or content from the owner's private or employer projects. Private files go in `private/`, which git ignores; check `git status` before every commit.
- Work on a branch and open a pull request. A sub-agent reviews it before merge. Never force push.
- Commit and pull request titles follow Conventional Commits and end with the GitHub issue number, for example `feat(wise-web): add discount field - #12`. `docs` titles may leave the number out. No co-author or attribution lines.
- Before a push, run locally only the lint, types and unit tests of the project you changed, such as `npx nx run-many -t lint typecheck test -p generator-core`, and the privacy check, which the push hook runs. Leave everything else to CI: `npm run check`, the end-to-end tests and the projects that depend on yours.
- `ci-ok` is the only required check. Add new CI jobs to its `needs`, and let a job be skipped only through `tools/src/ci-scope.ts`.
- When a project starts to read a file outside its folder, add the file to the `inputs` of the target in its `project.json`. Otherwise CI skips its tests when that file changes.

## Documentation

- `docs/human/` holds only what the owner said or decided. `docs/ai/` holds what agents found or propose. An accepted decision that is hard to reverse becomes an ADR.
- Keep what is useful later; delete what is outdated. No history or progress logs.

## Agent skills

### Issue tracker

Issues, specs and tickets live in GitHub Issues. See `docs/agents/issue-tracker.md`.

### Triage labels

The five default labels, unchanged. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` and `docs/adr/` in the root. See `docs/agents/domain.md`.
