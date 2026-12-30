import { expect, test } from '@playwright/test';

import { joinPages, makeItems, renderPages } from './page-breaks.ts';

const template = {
  template: 'invoice/libristo/0001',
  currency: 'HUF',
  website: 'www.example.com',
  vatCurrency: 'CZK',
  exchangeRate: '0.07',
};

const blocks =
  /^Description Qty[\s\S]*?^without VAT.*$|^Item (\d+) starts[\s\S]*?^Item \1 ends.*$|^VAT summary [\s\S]*?^0\.070000 .*$/gm;

/** Items of four lines each, with the price of this template. */
function makeRows(count: number): object[] {
  return makeItems(count).map((item) => ({ description: (item as { description: string }).description, price: '10' }));
}

// A page holds fewer than 20 of these items, so every block meets the end of a page.
for (const firstCount of [6, 14, 22]) {
  const counts = Array.from({ length: 8 }, (_, index) => firstCount + index);

  test(`invoices of ${String(firstCount)} to ${String(firstCount + 7)} items split no block`, async ({}, testInfo) => {
    for (const count of counts) {
      const pages = await renderPages({ ...template, items: makeRows(count) }, testInfo.outputPath(String(count)));

      expect(joinPages(pages, blocks, 'Description')).toEqual([
        ...Array.from({ length: count }, (_, index) => String(index + 1)),
        'VAT',
      ]);
      expect(pages.every((page) => page.includes('www.example.com'))).toBe(true);
    }
  });
}

for (const field of ['sellerAddress', 'buyerAddress', 'recipientAddress', 'vatNote']) {
  test(`a ${field} of several pages loses no line`, async ({}, testInfo) => {
    const lines = Array.from({ length: 200 }, (_, index) => `Line ${String(index + 1)}.`);
    const pages = await renderPages({ ...template, [field]: lines.join('\n') }, testInfo.outputPath(field));

    expect(pages.length).toBeGreaterThan(2);
    expect(new Set(pages.join('\n').match(/Line \d+\./g))).toEqual(new Set(lines));
    expect(pages.every((page) => page.includes('www.example.com'))).toBe(true);
  });
}
