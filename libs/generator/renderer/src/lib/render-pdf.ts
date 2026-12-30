import type { Browser } from 'playwright-core';

import { launchBrowser } from './launch-browser';

/** Leaves room for a 5 MB logo, which is 7 million characters in Base64, besides the fonts and long texts. */
const maxLength = 20_000_000;

/** Limits that a caller may tighten. */
export interface PdfOptions {
  /** Milliseconds for the whole rendering, from the start of the browser. */
  readonly timeLimit?: number;
}

/**
 * Prints a complete HTML document to PDF, with the paper size of its CSS. Scripts do not run, and nothing is loaded from
 * the network or from local files. Each call has its own browser, which is closed whatever happens. Fails with an error
 * that says why.
 */
export async function renderPdf(html: string, { timeLimit = 30_000 }: PdfOptions = {}): Promise<Uint8Array> {
  if (html.length > maxLength) {
    throw new Error(`The document is longer than ${String(maxLength)} characters`);
  }
  const start = performance.now();
  const browser = await launchBrowser(timeLimit);
  const { promise: tooLate, reject } = Promise.withResolvers<never>();
  const timer = setTimeout(
    () => {
      reject(new Error(`Making the PDF took longer than ${String(timeLimit / 1000)} s`));
    },
    timeLimit - (performance.now() - start),
  );
  try {
    return await Promise.race([printDocument(browser, html), tooLate]);
  } finally {
    clearTimeout(timer);
    await browser.close();
  }
}

async function printDocument(browser: Browser, html: string): Promise<Uint8Array> {
  // The browser reaches no network anyway; the offline mode is a second line of defence.
  const context = await browser.newContext({ javaScriptEnabled: false, offline: true });
  const page = await context.newPage();
  // The time limit of the caller covers this step too.
  await page.setContent(html, { timeout: 0 });
  return page.pdf({ preferCSSPageSize: true, printBackground: true });
}
