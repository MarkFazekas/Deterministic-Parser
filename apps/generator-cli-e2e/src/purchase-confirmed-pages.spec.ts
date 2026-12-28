import { expect, test } from '@playwright/test';

import { renderPages } from './page-breaks.ts';

const blocks = [
  /^Your purchase is confirmed$/m,
  /^Lesson start$[^]*^Lesson end$/m,
  /^Subtotal .*\nCoupon: WELCOME .*\n\(20% off once\)\nSales tax .*\nTotal paid .*$/m,
];

// The address moves each of the blocks below it over the end of the first page.
for (const count of [1, 16, 22, 28, 34, 40, 46, 52]) {
  test(`a receipt with an address of ${String(count)} lines splits no block`, async ({}, testInfo) => {
    const document = {
      template: 'invoice/purchase-confirmed/0001',
      currency: 'USD',
      customerAddress: Array.from({ length: count }, (_, index) => `Line ${String(index + 1)}`).join('\n'),
      productName: 'Lesson start\nsecond line\nthird line\nLesson end',
      price: '64',
      couponCode: 'WELCOME',
      couponDuration: 'once',
      discountRate: '20',
      taxRate: '10',
    };

    const pages = await renderPages(document, testInfo.outputPath(String(count)));

    expect(pages.join('\n')).toContain(`Line ${String(count)}\n`);
    expect(blocks.filter((block) => pages.every((page) => !block.test(page)))).toEqual([]);
  });
}
