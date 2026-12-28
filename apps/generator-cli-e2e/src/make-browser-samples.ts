import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import { type Browser, chromium } from '@playwright/test';

import { printedAddress, printedDate } from './browser-header.ts';
import { runCli } from './cli.ts';
import { withoutDates } from './read-pdf.ts';
import { type BrowserSample, findBrowserSamples } from './samples.ts';

/** The header and footer of Chromium itself, copied because the original always prints the current time. */
const headerStyle = `<style>
  .row { display: flex; box-sizing: border-box; width: 100%; padding: 0 24pt; font-size: 8pt; white-space: nowrap; }
  .middle { flex: 1; padding-left: 30pt; text-align: center; }
</style>`;
const headerTemplate = `${headerStyle}
<div class="row"><span>${printedDate}</span><span class="title middle"></span></div>`;
const footerTemplate = `${headerStyle}
<div class="row"><span class="url"></span><span class="middle"></span>
<span><span class="pageNumber"></span>/<span class="totalPages"></span></span></div>`;

// As in the CLI: hinting depends on the machine and moves the letters.
const browser = await chromium.launch({ args: ['--font-render-hinting=none'] });
for (const sample of findBrowserSamples()) {
  process.stdout.write(`${sample.name}/${path.basename(sample.browserPdf)}: ${await makePdf(browser, sample)}\n`);
}
await browser.close();

/** Prints the document of a sample, and keeps the old file when only its date would change. */
async function makePdf(openBrowser: Browser, { input, browserPdf, settings }: BrowserSample): Promise<string> {
  // The document that the UI prints; a test of the UI compares the two.
  const html = runCli(['fill', input]);
  const { scale = 1, margin, hasHeaderAndFooter = false } = settings;
  // Margins chosen in the print dialog replace those of the document, which Playwright has no option for.
  const body =
    margin === undefined
      ? html
      : html.replace('</head>', () => `<style>@page { margin: ${String(margin)}mm; }</style></head>`);
  const page = await openBrowser.newPage({ javaScriptEnabled: false });
  await page.route('**/*', (route) => route.fulfill({ contentType: 'text/html; charset=utf-8', body }));
  await page.goto(printedAddress);
  const pdf = await page.pdf({
    preferCSSPageSize: true,
    // Both as in the print dialog, unlike in the CLI.
    printBackground: false,
    tagged: true,
    scale,
    displayHeaderFooter: hasHeaderAndFooter,
    headerTemplate,
    footerTemplate,
  });
  await page.close();
  if (existsSync(browserPdf) && withoutDates(readFileSync(browserPdf)) === withoutDates(pdf)) {
    return 'unchanged';
  }
  writeFileSync(browserPdf, pdf);
  return 'made';
}
