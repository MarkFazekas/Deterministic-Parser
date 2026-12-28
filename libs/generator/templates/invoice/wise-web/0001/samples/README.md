# Samples printed by a browser

`output.pdf` comes from the command line. Each `output-browser*.pdf` is the same input, printed by Chromium from the document that the UI prints. `npm run samples:browser` makes them again.

| File                               | Samples                     | Print settings                                     |
| ---------------------------------- | --------------------------- | -------------------------------------------------- |
| `output-browser.pdf`               | `standard`                  | Those of the document: A4, margins 6 mm and 0      |
| `output-browser-scale-80.pdf`      | `standard`, `several-pages` | Scale 80%                                          |
| `output-browser-margins.pdf`       | `standard`                  | Margins of 10 mm on all sides                      |
| `output-browser-header-footer.pdf` | `standard`, `several-pages` | Margins of 10 mm, with the browser's header/footer |

What a schema meets, compared with `output.pdf`:

- **Default:** every word is at the same place. The PDF is tagged.
- **Scale:** type sizes and row heights are 80%, the top margin is not. The page stays A4, so the table is wider in proportion: columns and totals move to the right, and 24 pt becomes 19.2 pt.
- **Margins:** everything starts 28.5 pt further right and 11.3 pt lower. The table is narrower, so its number columns move to the left. The band no longer touches the edges of the page.
- **Pages:** both settings break the pages elsewhere. Beside long terms, the totals come at another point of the text.
- **Header and footer:** 8 pt, in a font of the system instead of the invoice's, on every page. At the top are the date with the time and the title `Invoice <number>`, at the bottom the address and `1/5`. In the text of the PDF they come after the invoice text of their page. Chromium leaves both out when the margin has no room for them, as with the 6 mm of the document.
- **Fonts:** the document asks for Arial first. Where it is installed, the PDF has `ArialMT` and `Arial-BoldMT`, as in `output-arial.pdf`; these files have Arimo.

Not here, because they add nothing: without background graphics the band is still printed, since the document asks for exact colours, and these files are printed that way. The paper size comes from the document.

The files are made with Playwright, not by hand in the print dialog. The margins are put into the CSS, and the header and footer copy those of Chromium with a fixed date and an invented address. `Creator` is `Chromium`; do not rely on it, because another browser may write something else.
