import { readFileSync } from 'node:fs';
import path from 'node:path';

import { expect, test } from '@playwright/test';

import { printedAddress, printedDate } from './browser-header.ts';
import { readPdf, readPlacedTexts } from './read-pdf.ts';
import { findBrowserSamples } from './samples.ts';

/** Fonts whose licence allows them in the repository. The browser may take others from the machine. */
const freeFonts = new Set(['Arimo-Bold', 'Arimo-Regular', 'NotoSans-Regular']);

const pointsPerMillimetre = 72 / 25.4;
/** A4, in points. */
const paperHeight = 297 * pointsPerMillimetre;

const samples = findBrowserSamples();

test('finds every PDF printed by a browser', () => {
  expect(samples).toHaveLength(6);
});

// Only reads the committed files: another version of the browser may print them differently.
for (const { name, input, pdf, browserPdf, settings } of samples) {
  test(`${name}/${path.basename(browserPdf)} has the text of the invoice`, async () => {
    const expectedPages = await readPdf(pdf);
    const pages = await readPdf(browserPdf);
    const expected = readInvoice(expectedPages.map(({ lines }) => condense(lines.join(''))));
    const { invoiceNumber } = JSON.parse(readFileSync(input, 'utf8')) as { readonly invoiceNumber: string };
    // The browser writes its header and footer after the text of the page.
    const endings = pages.map((_, index) =>
      settings.hasHeaderAndFooter === true
        ? condense(
            `${printedDate}Invoice ${invoiceNumber}${printedAddress}${String(index + 1)}/${String(pages.length)}`,
          )
        : '',
    );
    const texts = pages.map(({ lines }) => condense(lines.join('')));

    expect(texts.filter((text, index) => !text.endsWith(endings[index] ?? ''))).toEqual([]);
    expect(readInvoice(texts.map((text, index) => text.slice(0, text.length - (endings[index] ?? '').length)))).toEqual(
      expected,
    );
    expect(new Set(pages.map(({ size }) => String(size)))).toEqual(
      new Set(expectedPages.map(({ size }) => String(size))),
    );
    expect(pages.flatMap(({ fonts }) => fonts).filter((font) => !freeFonts.has(font))).toEqual([]);
  });
}

for (const { name, browserPdf, settings } of samples) {
  test(`${name}/${path.basename(browserPdf)} has the scale and the margins of its name`, async () => {
    const { scale = 1, margin = 0, hasHeaderAndFooter = false } = settings;
    const pages = await readPlacedTexts(browserPdf);

    const heading = pages[0]?.find(({ text }) => text === 'Invoice');
    expect(heading?.size).toBeCloseTo(24 * scale, 1);
    // The document has a padding of 19 mm.
    expect(heading?.left).toBeCloseTo((margin + 19 * scale) * pointsPerMillimetre, 0);

    // The header and the footer stay in the margin, clear of the invoice.
    const edge = margin * pointsPerMillimetre;
    const outside = pages.map((texts) =>
      texts
        .filter(({ text }) => text.trim() !== '')
        .filter(({ baseline, size }) => baseline < edge || baseline + size > paperHeight - edge)
        .map(({ text }) => text)
        .join(''),
    );
    const expected = pages.map((_, index) =>
      hasHeaderAndFooter ? `${printedAddress}${String(index + 1)}/${String(pages.length)}` : '',
    );
    expect(outside.map((text) => text.slice(text.indexOf('https')))).toEqual(expected);
    expect(outside.map((text) => text.startsWith(printedDate))).toEqual(pages.map(() => hasHeaderAndFooter));
  });
}

/** Joins the pages without what depends on the page breaks: the repeated table header and the place of the totals. */
function readInvoice(pages: readonly string[]): { readonly text: string; readonly totals: string } {
  const text = pages.join('').replaceAll(condense('Description Unit cost QTY Amount'), '');
  const [totals = ''] =
    new RegExp(String.raw`SUBTOTAL.*?${condense('INVOICE TOTAL US')}\$[\d,]+\.\d\d`).exec(text) ?? [];
  expect(totals).not.toBe('');
  return { text: text.replace(totals, () => ''), totals };
}

function condense(text: string): string {
  return text.replaceAll(/\s/g, '');
}
