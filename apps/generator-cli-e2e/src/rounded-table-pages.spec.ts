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
        sellerNumbers: 'Account\nfirst number\nsecond number',
      };
      const pages = await renderPages(document, testInfo.outputPath(String(count)));

      expect(joinPages(pages, blocks, 'Product')).toEqual([
        ...Array.from({ length: count }, (_, index) => String(index + 1)),
        'Total',
        'Seller',
      ]);
      // At least one item goes along with the totals, so the header never stands above them alone.
      expect(pages.map((page) => page.includes('Product Qty Price VAT Total'))).toEqual(
        pages.map((page) => /^Item \d+ starts/m.test(page)),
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
