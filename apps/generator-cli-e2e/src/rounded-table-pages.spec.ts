import { expect, test } from '@playwright/test';

import { joinPages, makeItems, renderPages } from './page-breaks.ts';

const template = { template: 'invoice/rounded-table/0001', currency: 'USD' };

const blocks =
  /^Product Qty Price VAT Total$|^Item (\d+) starts.*\nsecond line\nthird line\nItem \1 ends$|^Total excl\. VAT .*\nVAT 0% .*\nTotal incl\. VAT .*$|^Seller .*\nfirst number\nsecond number$/gm;

// The first two pages hold fewer than 21 of these items, so every block meets the end of a page.
for (const firstCount of [1, 8, 15]) {
  const counts = Array.from({ length: 7 }, (_, index) => firstCount + index);

  test(`invoices of ${String(firstCount)} to ${String(firstCount + 6)} items split no block`, async ({}, testInfo) => {
    for (const count of counts) {
      const document = {
        ...template,
        items: makeItems(count),
        sellerName: 'Seller',
        sellerNumbers: 'IBAN\nfirst number\nsecond number',
      };
      const pages = await renderPages(document, testInfo.outputPath(String(count)));
      // The table goes on with its totals, so its header is also above them.
      const found = joinPages(pages, blocks, 'Product').filter((block) => block !== 'Product');

      expect(found).toEqual([...Array.from({ length: count }, (_, index) => String(index + 1)), 'Total', 'Seller']);
      expect(pages.map((page) => page.includes('Product Qty Price VAT Total'))).toEqual(
        pages.map((page) => /^Item \d+ starts|^Total excl/m.test(page)),
      );
    }
  });
}

for (const field of ['customerAddress', 'recipientAddress', 'sellerAddress', 'sellerNumbers']) {
  test(`a ${field} of several pages loses no line`, async ({}, testInfo) => {
    const lines = Array.from({ length: 150 }, (_, index) => `Line ${String(index + 1)}.`);
    const pages = await renderPages({ ...template, [field]: lines.join('\n') }, testInfo.outputPath(field));

    expect(pages.length).toBeGreaterThan(2);
    expect(pages.join('\n').match(/Line \d+\./g)).toEqual(lines);
  });
}
