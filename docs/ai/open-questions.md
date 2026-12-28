# Open questions

Questions the owner has not decided yet. Remove a question once its answer is in `docs/human/` or an ADR.

## Generator

1. **Print variants for parser tests.** Chromium makes [variants of Wise Web](../../libs/generator/templates/invoice/wise-web/0001/samples/README.md) with another scale, other margins, and its header and footer, but not through the print dialog. Still missing: a PDF printed by hand from the dialog of Chrome or Edge, which confirms that they are realistic.
2. **Fonts.** Which free font stands in for each protected one? For Arial it is [Arimo](../../libs/generator/shared/src/fonts/arimo/README.md). Check whether Selawik has the same widths as Segoe UI. A renderer in WSL or a container does not see the Windows fonts unless it is given access. Proposal: templates name the original font first and the free one second, and only font files whose licence allows it are in the repository. CI never regenerates the PDFs made on Windows. Before committing a PDF, check that the font's embedding permission (`fsType`) and its licence allow it. Regenerating the Windows PDFs after a template change should be one command.
3. **Missing data.** Proposal: the currency is mandatory, and the UI warns when seller tax number, tax or payment details are missing.
4. **Does every template need its own UI page?** For now, yes. The owner wants to look at it again at about 100 UI pages: how much code can be shared, and what a page costs. Proposal: the page becomes optional, for templates that people really fill in by hand; the others stay usable through the CLI.
