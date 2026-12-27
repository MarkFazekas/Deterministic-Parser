# Open questions

Questions the owner has not decided yet. Remove a question once its answer is in `docs/human/` or an ADR. Questions about character extraction are in [PDF extraction libraries](research/pdf-extraction-libraries.md#open-decisions-for-the-owner).

## Parser

1. **What does "no leftover characters" mean?** Are repeated headers and page numbers counted? Must fixed labels be matched explicitly?
2. **What if two schemas both parse a file completely?** The brief takes the first success, which makes the order significant.
3. **OCR results.** Proposal: a result that went through OCR is marked, because its characters may be wrong.
4. **Does each generator template version correspond to exactly one parser schema?** Or can one schema cover several versions, and one version need several schemas?

## Generator

5. **Print variants for parser tests.** Browser and print settings shift the layout. Proposal: Playwright produces variants (paper size, margins, scale, browser header and footer), and a few PDFs printed by hand confirm that they are realistic.
6. **Fonts.** Which free font stands in for each protected one? For Arial it is [Arimo](../../libs/generator/templates/invoice/wise-web/0001/model/src/fonts/README.md). Check whether Selawik has the same widths as Segoe UI. A renderer in WSL or a container does not see the Windows fonts unless it is given access. Proposal: templates name the original font first and the free one second, and only font files whose licence allows it are in the repository. CI never regenerates the PDFs made on Windows. Before committing a PDF, check that the font's embedding permission (`fsType`) and its licence allow it. Regenerating the Windows PDFs after a template change should be one command.
7. **Missing data.** Proposal: the currency is mandatory, and the UI warns when seller tax number, tax or payment details are missing.
8. **Does every template need its own UI page?** For now, yes. The owner wants to look at it again at about 100 UI pages: how much code can be shared, and what a page costs. Proposal: the page becomes optional, for templates that people really fill in by hand; the others stay usable through the CLI.
