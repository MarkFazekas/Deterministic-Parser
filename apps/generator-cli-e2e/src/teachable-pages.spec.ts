import { expect, test } from '@playwright/test';

import { renderPages } from './page-breaks.ts';

const blocks = [
  /^Order Number: 20417\nPurchased Date: 09 Mar 2027/m,
  /^Pottery\n?.*\$64\n[^]*Total \(USD\)/m,
  /^Provider\n[^]*Office end$/m,
  /^Questions about this payment\? .*\n© Brightwater$/m,
];

// The address moves each of the blocks below it over the end of the first page.
for (const count of [1, 12, 18, 24, 30, 36, 42]) {
  test(`a receipt with an address of ${String(count)} lines splits no block`, async ({}, testInfo) => {
    const document = {
      template: 'invoice/teachable/0001',
      currency: 'USD',
      schoolName: 'Harbour School',
      ownerName: 'Brightwater',
      supplierAddress: 'Office start\nsecond line\nthird line\nOffice end',
      billingAddress: Array.from({ length: count }, (_, index) => `Line ${String(index + 1)}`).join('\n'),
      orderNumber: '20417',
      purchaseDate: '2027-03-09',
      productName: 'Pottery',
      price: '64',
    };

    const pages = await renderPages(document, testInfo.outputPath(String(count)));

    expect(pages.join('\n')).toContain(`Line ${String(count)}\n`);
    expect(blocks.filter((block) => pages.every((page) => !block.test(page)))).toEqual([]);
  });
}
