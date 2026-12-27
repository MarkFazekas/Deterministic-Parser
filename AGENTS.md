# Deterministic Parser

Parses born-digital PDFs into structured data with a library of versioned schemas, and generates the test documents for it. The product contains no AI.

The project is at the planning stage: there is no code, build or test command yet.

## Read first

- `docs/human/product.md`: what is being built and in what order.
- `docs/human/engineering.md`: quality, tooling, git, CI and sub-agent rules. They are binding.
- `docs/ai/`: research and proposals. Not binding until the owner accepts them.
- `private/kickoff-brief.hu.md`: the owner's original brief, verbatim and in Hungarian. It exists only on the owner's machine. Read it when the condensed requirements leave the intent unclear.

## Always

- If you are the main session: delegate research, implementation and review to sub-agents, coordinate them, and keep your own context small. If you are a sub-agent: do the assigned work yourself.
- Talk to the owner in Hungarian. Write everything in the repository in English.
- This repository is public. Never commit a real invoice, personal data, or content from the owner's private or employer projects. Private files go in `private/`, which git ignores; check `git status` before every commit.
- Work on a branch and open a pull request. A sub-agent reviews it before merge. Never force push.
- Commit and pull request titles follow Conventional Commits, for example `feat(generator): add invoice totals`. No co-author or attribution lines.
- `ci-ok` is the only required check. Add new CI jobs to its `needs`.

## Documentation

- `docs/human/` holds only what the owner said or decided. `docs/ai/` holds what agents found or propose.
- Keep what is useful later; delete what is outdated. No history or progress logs.

## Agent skills

### Issue tracker

Issues, specs and tickets live in GitHub Issues. See `docs/agents/issue-tracker.md`.

### Triage labels

The five default labels, unchanged. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` and `docs/adr/` in the root, both created when first needed. See `docs/agents/domain.md`.
