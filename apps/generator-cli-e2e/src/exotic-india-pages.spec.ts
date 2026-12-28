import { expect, test } from '@playwright/test';

import { makeItems, renderPages } from './page-breaks.ts';

const document = {
  template: 'invoice/exotic-india/0001',
  currency: 'USD',
  discount: '1',
  sellerAddress: 'Seller 1\nSeller 2\nSeller 3',
  billingAddress: 'Client 1\nClient 2\nClient 3\nClient 4',
};

const blocks =
  /^Item (\d+) starts\n(?:\$20\n)?second line\nthird line\nItem \1 ends\nQuantity: 2(?:\n\$20)?$|^Adjustments \(Coupon\) \(-\)\$1\nOrder Total \$\d+$|^EXPORTER ADDRESS[^]*Client 4$/gm;

// The first page holds fewer than 5 of these items and the next ones fewer than 8, so every block meets a page end.
for (const firstCount of [1, 7]) {
  const counts = Array.from({ length: 6 }, (_, index) => firstCount + index);

  test(`invoices of ${String(firstCount)} to ${String(firstCount + 5)} items split no block`, async ({}, testInfo) => {
    for (const count of counts) {
      const pages = await renderPages({ ...document, items: makeItems(count) }, testInfo.outputPath(String(count)));

      const found = pages.flatMap((page) =>
        Array.from(page.matchAll(blocks), ([block, item]) => item ?? block.split(' ', 1)[0]),
      );
      const items = Array.from({ length: count }, (_, index) => String(index + 1));
      expect(found).toEqual([...items, 'Adjustments', 'EXPORTER']);
    }
  });
}
