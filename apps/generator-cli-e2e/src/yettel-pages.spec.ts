import { createCanvas, loadImage } from '@napi-rs/canvas';
import { expect, test } from '@playwright/test';

import { joinPages, makeItems, renderPages } from './page-breaks.ts';
import { drawPdf, readPdf } from './read-pdf.ts';
import { findSamples } from './samples.ts';

const template = {
  template: 'invoice/yettel/0001',
  currency: 'HUF',
  invoiceNumber: 'WW-63',
  software: 'Example Ledger',
};

const blocks =
  /^Description Period .*$|^Item (\d+) starts\nsecond line\nthird line\nItem \1 ends\n1?[^]*?20,00$|^Total \d.*$/gm;

// The first page of the appendix holds about 12 of these items, so every block meets the end of a page.
for (const firstCount of [1, 9, 17]) {
  const counts = Array.from({ length: 8 }, (_, index) => firstCount + index);

  test(`appendices of ${String(firstCount)} to ${String(firstCount + 7)} items split no block`, async ({}, testInfo) => {
    for (const count of counts) {
      const sections = [{ phoneNumber: '0063', name: 'Tales', items: makeItems(count) }];
      const pages = await renderPages({ ...template, sections }, testInfo.outputPath(String(count)));
      const [first = '', ...appendix] = pages;

      expect(first).toContain(`1/${String(pages.length)}`);
      expect(
        joinPages(appendix, blocks, 'Description').filter((block) => /^(?:\d|no table header)/.test(block)),
      ).toEqual(Array.from({ length: count }, (_, index) => String(index + 1)));
      for (const [index, page] of appendix.entries()) {
        expect(page).toContain('Bill annex / Invoice Appendix');
        expect(page).toContain('WW-63');
        expect(page).toContain('Example Ledger');
        expect(page).toContain(`${String(index + 2)}/${String(pages.length)}`);
        // The name of the program is the last line, and no heading stands right above it.
        expect(page.split('\n').at(-2)).not.toMatch(/^(?:Tales|Mobile number|Telecom services|.* summary|Tax rate.*)$/);
      }
    }
  });
}

for (const field of ['notes', 'payerAddress', 'appendixNote', 'serviceNote', 'customerAddress']) {
  test(`${field} of several pages loses no line`, async ({}, testInfo) => {
    const lines = Array.from({ length: 200 }, (_, index) => `Line ${String(index + 1)}.`);
    const pages = await renderPages({ ...template, [field]: lines.join('\n') }, testInfo.outputPath(field));

    expect(pages.length).toBeGreaterThan(2);
    // The address of the customer stands on the first page and in the appendix.
    expect(pages.join('\n').match(/Line \d+\./g)).toEqual(field === 'customerAddress' ? [...lines, ...lines] : lines);
  });
}

/** The rows with a line: those above a sum or the amount to pay, and the last one of each table header. */
const ruledRows = new RegExp(
  [
    '^Description ',
    '^Mobile number Telecom',
    '^Tax rate ',
    String.raw`^Total \d`,
    ' number fees ',
    '^Fees in total ',
    '^Remaining balance ',
    '^Closing balance ',
    // Not the band, which has the currency.
    '^To pay [^a-zA-Z€]+$',
  ].join('|'),
  'gm',
);

/** Counts the thin dark lines across the page, where a CSS pixel is one pixel. The band around the amount is higher. */
async function countLines(png: Buffer): Promise<number> {
  const image = await loadImage(png);
  const context = createCanvas(image.width, image.height).getContext('2d');
  context.drawImage(image, 0, 0);
  // Each table reaches from the left of this part to its right.
  const [left, width] = [70, 540];
  const { data } = context.getImageData(left, 0, width, image.height);
  const isDark = Array.from({ length: image.height }, (_, row) =>
    Array.from({ length: width }, (_pixel, column) => data[(row * width + column) * 4] ?? 255).every(
      (red) => red < 128,
    ),
  );
  return isDark.filter((dark, row) => dark && isDark[row - 1] !== true && isDark[row + 2] !== true).length;
}

const samples = findSamples().filter(({ name }) => name.startsWith('invoice/yettel/0001/'));

for (const { name, pdf } of samples) {
  test(`${name} has the line of every sum and table header`, async () => {
    const pages = await readPdf(pdf);
    const images = await drawPdf(pdf);

    expect(await Promise.all(images.map((image) => countLines(image)))).toEqual(
      pages.map(({ lines }) => lines.join('\n').match(ruledRows)?.length ?? 0),
    );
  });
}
