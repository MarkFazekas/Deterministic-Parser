import { expect, test } from '@playwright/test';

import { joinPages, makeItems, renderPages } from './page-breaks.ts';

const seller = 'Brightwater Networks Ltd.';
const template = {
  template: 'invoice/linkedin/0001',
  currency: 'USD',
  sellerName: seller,
  sellerAddress: '14 Example Street',
  sellerTaxId: 'EX000000014',
};

const blocks =
  /^Item Description Rate Quantity Price$|^(\d+)\nItem \1 starts\nsecond line\nthird line\nItem \1 ends\nUSD10\.00 2 USD20\.00$|^Subtotal .*\nVAT .*\nTotal .*\nPayment .*\nBalance .*$|^Prices are .*\nYou may .*\nHave questions .*$/gm;

function expectedBlocks(count: number): string[] {
  return [...Array.from({ length: count }, (_, index) => String(index + 1)), 'Subtotal', 'Prices'];
}

/** The page number, the heading and the footer, which every page has. */
function expectFrames(pages: readonly string[]): void {
  for (const [index, page] of pages.entries()) {
    const start = `Page ${String(index + 1)} of ${String(pages.length)}\nTax Invoice from ${seller}\n`;
    expect(page.slice(0, start.length)).toBe(start);
    expect(page.trimEnd()).toMatch(/\nBrightwater Networks Ltd\., 14 Example Street\nVAT: EX000000014$/);
  }
}

// The first two pages hold fewer than 14 of these items, so every block meets the end of a page.
for (const firstCount of [1, 8]) {
  const counts = Array.from({ length: 7 }, (_, index) => firstCount + index);

  test(`invoices of ${String(firstCount)} to ${String(firstCount + 6)} items split no block`, async ({}, testInfo) => {
    for (const count of counts) {
      const pages = await renderPages({ ...template, items: makeItems(count) }, testInfo.outputPath(String(count)));

      expect(joinPages(pages, blocks, 'Item')).toEqual(expectedBlocks(count));
      expectFrames(pages);
    }
  });
}

test('details of several pages lose no line, also beside a footer of many lines', async ({}, testInfo) => {
  const lines = Array.from({ length: 150 }, (_, index) => `Line ${String(index + 1)}.`);
  const sellerAddress = Array.from({ length: 60 }, (_, index) => `Street ${String(index + 1)}`).join(', ');
  const document = { ...template, sellerAddress, customerDetails: lines.join('\n') };
  const pages = await renderPages(document, testInfo.outputPath('details'));

  expect(pages.length).toBeGreaterThan(3);
  expect(pages.join('\n').match(/^Line \d+\.$/gm)).toEqual(lines);
  expect(pages.filter((page) => !page.includes('Street 60'))).toEqual([]);
});
