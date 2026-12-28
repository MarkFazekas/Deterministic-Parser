# Review one schema

Look first for a wrong or missing value in a complete result, above all without a warning. Work read-only: change neither the branch nor the pull request. CI runs the test suites.

1. **Expected results.** Draw at least half of the new cases, the difficult ones first, and compare each `expected.json` with the page, field by field.
2. **Attacks.** Repeat a few of [parser-attacks.md](parser-attacks.md), then find what this layout makes possible and the list does not have. Add a new kind of attack to the list.
3. **Originals.** Run `npm run -s dev-loop -- parse <folder> <layout>` in the worktree of the branch, compare the counts with those of the pull request, and compare some originals, chosen at random, with their pages.
4. **Shared code.** Results of other schemas are unchanged, what moved is the same in both schemas, and nothing is copied that a shared module has.
5. **Independence.** The schema and its tests take nothing but PDFs from the generator ([ADR 0001](../../../docs/adr/0001-generator-and-parser-are-independent.md)), and the shared models are unchanged unless several schemas prove the field ([ADR 0003](../../../docs/adr/0003-each-schema-owns-its-output-model.md)).
6. **Privacy.** Do the [privacy review](SKILL.md#privacy-review).

Report real problems only, the most serious first, each with its place, a document that shows it and a suggested fix, marked "fix before merge" or "can wait". What is rare and fails safely can wait. Give counts and general reasons for originals, never their content. Say what you ran and what you only read, and whether it can be merged.
