# Owner's workflow compared with the mattpocock skills

Input for the first `/grill-with-docs` session. Compares the [owner's rules](../human/engineering.md) and the habits seen in the owner's earlier projects with mattpocock-skills 1.3.1. Everything under "Proposal" is open until the owner decides.

## Already aligned

- **Tests.** `/tdd` tests behaviour at a few agreed public seams. That matches "regression and flow tests over many unit tests".
- **Thin front ends.** The deep-module vocabulary of `/codebase-design` describes the same rule: one core interface, with UI, CLI and MCP as adapters.
- **Review before merge.** `/code-review` runs two sub-agents, one for standards and one for the spec.
- **Lean documentation.** The skills create the glossary and ADRs only when there is something to record.
- **Issue tracker.** GitHub Issues, decided by the owner.
- **English repository, conversation in Hungarian.** The skills do not prescribe a conversation language.

## Differences that need a decision

| # | Topic | Owner | Skills | Proposal |
| --- | --- | --- | --- | --- |
| 1 | Documentation layout | `docs/human` and `docs/ai` | `GLOSSARY.md` in the root, `docs/adr/`, `docs/agents/` | Keep both. Leave the skill paths at their defaults, because the skills look there. `docs/human` holds requirements, `docs/ai` holds research and proposals, and ADRs hold decisions the owner has accepted |
| 2 | Decision records | Earlier projects kept them inline in one architecture file, which grew very long | One short ADR per hard-to-reverse decision | Use ADRs |
| 3 | Research notes | `docs/ai`, kept while useful | `/wayfinder` leaves research on branches that are never merged | Merge useful research into `docs/ai/research` |
| 4 | Pull request size | Branch and pull request, reviewed before merge | `/implement` commits to the current branch; `/implement-spec` builds a whole spec on one integration branch | One pull request per ticket with `/implement`. Use `/implement-spec` only for small, independent tickets |
| 5 | Parallel work | Only with a real gain; prefer CI over local CPU | `/implement-spec` starts as many implementers as there are ready tickets | At most 2 or 3 implementers. Each runs focused tests locally and leaves the full suite to CI |
| 6 | Specs | No history book | `/to-spec` writes long user story lists | The spec lives in a GitHub issue and closes with the work, so `docs/` stays lean |

## Not covered by the skills

These come from the owner's rules or earlier projects and need their own setup: strict lint configurations, protected `main` with signed commits, path-scoped CI and releases, private-invoice handling, and generated contracts with a drift check.

## Questions for the grilling session

### Contracts

1. **Which side owns the JSON contract?** The generator core is TypeScript, but the brief asks for Pydantic JSON input. The owner's earlier full-stack project used Pydantic as the source, exported a committed contract file, generated the Zod schemas from it, and failed CI on drift. Proposal: do the same here, so that generator input and parser output share one invoice model. The cost is a small Python package during the generator phase.
2. **Is a render endpoint acceptable?** A UI that runs only in the browser cannot produce the same PDF as the CLI from HTML + CSS templates. Proposal: a small stateless endpoint on the same core. See [invoice generator and rendering](research/invoice-generator-and-rendering.md), which lists further decisions.

### Vocabulary

3. **"Schema" has several meanings:** the parser for one document layout, the shape of the output data, and JSON Schema. The parser unit needs its own name.
4. **"Template" and "version":** does each generator template correspond to exactly one parser schema? When does a layout change make a new version, and when is it a setting?

### Parser

5. **What does "no leftover characters" mean?** Are hidden text, repeated headers and page numbers counted? Must fixed labels be matched explicitly? Whitespace cannot be counted reliably. See [PDF extraction libraries](research/pdf-extraction-libraries.md).
6. **What if two schemas both parse a file completely?** The brief takes the first success, which makes the order significant.

### Scope and legal

7. **Which UI framework?** The TypeScript reference uses Angular. Proposal: Angular, so that its lint setup carries over.
8. **Licence.** The repository is public and has none, so nobody else may reuse the code. The Python reference uses MIT.
9. **Brand look-alikes.** Template names and designs such as Stripe and Wise in a public repository need a rule. The supplied Wise Word file is third-party material and is not committed.

### Tooling

10. **Exceptions to the TypeScript style rules.** The reference bans hex colours and `!important`, which suits an app but not document templates, especially uploaded ones.
11. **Coverage gate.** One earlier project required 80%, another had none.
12. **Commit suffix.** The TypeScript reference requires a ticket suffix. The brief asks only for Conventional Commits, so none is used now.
