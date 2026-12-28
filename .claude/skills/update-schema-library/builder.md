# Build one layout

You get one layout: a file with its documents and their common texts. Decide by the order in [SKILL.md](SKILL.md#decide-without-asking); write a missing rule into your report, never ask about a document. The [guide for template authors](../../../libs/generator/templates/README.md) says how a template is made. All commands start with `npm run -s dev-loop --`.

1. **Measure.** Run `measure` on the newest document, and on others until every variation in the layout file is seen: wordings, optional parts, currencies, tax, several pages. Look at the pictures of the pages too. Done when you can list the fixed texts, the fields and the settings.
2. **Scaffold.** `scaffold <type>/<name>/<version>` writes and registers an empty template that passes all checks. For a new version of a design, copy its parts into it.
3. **Design.** Write the input schema, the calculation, the body and the styles. Take the English labels of the original where it has some; otherwise translate them, and compare those texts by position only.
4. **Compare.** For at least three originals, chosen for their differences, write an input file with the real data to `private/dev-loop/inputs/` of the main clone, render it there with the CLI, and run `compare <original> <ours>`. Done when each prints `PASS`, or when each remaining difference is a defect of the original, a translation or a rule, and named in the pull request without private values. The limits are in `apps/dev-loop/src/compare/compare-pdfs.ts`; never loosen one for a single layout.
5. **Samples and tests.** Write sample pairs and tests as the guide says, with invented data only.
6. **Schema.** Not possible before the parser has its engine (#55). Then: write the schema until the parser reads every original of the layout completely, and test it with the sample PDFs.
7. **Check privacy.** Commit, write the text of the pull request to a file, and run `privacy <that file>`. Remove what it finds from the commits too, not only in a later one. Allow a text in `apps/dev-loop/allowed.txt` only if it is a generic label, a fixed text of the design or the name of the issuing company. `git config core.hooksPath .githooks` lets Git run this check before every push.
8. **Look for yourself.** The privacy check does not see what a picture shows, a low-detail logo in another size, or a number with fewer than five digits. Look at every sample PDF once before the push.

Report: the pull request, the documents compared with their results, decisions in one line each, missing rules, and the time it took.
