import { expect, test } from '@playwright/test';

import { joinPages, makeItems, renderPages } from './page-breaks.ts';

const fields = {
  currency: 'USD',
  sellerName: 'Brightwater Art School',
  helpNote: 'Help starts\nsecond line\nthird line\nHelp ends',
};

// The sum has to stay with the last item, and each heading with the first row below it.
const blocks =
  /^Item ID Item name Quantity Price Subtotal$|^Item (\d+) starts\nsecond line\n[^]*?^Item \1 ends$(?:\nPurchase Total \$.*)?|^Amount details\nItem Subtotal\nPurchase Total .*$|^Customer details\nContact information\nBrightwater Art School$|^Need help\? Help starts\n[^]*?^Help ends$/gm;

// A page holds fewer than 24 of these items, so every block meets the end of a page.
const cases = ['0001', '0002'].flatMap((version) => [1, 9, 17].map((firstCount) => ({ version, firstCount })));

for (const { version, firstCount } of cases) {
  const template = `invoice/transaction-details/${version}`;
  const counts = Array.from({ length: 8 }, (_, index) => firstCount + index);

  test(`payments for ${String(firstCount)} to ${String(firstCount + 7)} items split no block in ${version}`, async ({}, testInfo) => {
    for (const count of counts) {
      const pages = await renderPages(
        { template, ...fields, items: makeItems(count) },
        testInfo.outputPath(String(count)),
      );

      const items = Array.from({ length: count }, (_, index) => String(index + 1));
      expect(pages.filter((page) => page.startsWith('Purchase Total'))).toEqual([]);
      expect(joinPages(pages, blocks, 'Item')).toEqual([...items, 'Amount', 'Customer', 'Need']);
    }
  });
}

// Here the amounts stay together too, and no line of the last parts is alone.
const oldestBlocks =
  /^Order details Quantity Price Subtotal$|^Item (\d+) starts\n[^]*?^Item \1 ends$|^Your Payment\nPurchase Total [^]*?^Net Amount|^Contact information Brightwater Art School$|^Need help\?\nHelp starts\n[^]*?^Help ends$|^Memo Memo starts\nMemo ends$/gm;

// A page holds at most 12 of these items, so every block meets the end of a page.
for (const firstCount of [1, 5, 9]) {
  const counts = Array.from({ length: 4 }, (_, index) => firstCount + index);

  test(`payments for ${String(firstCount)} to ${String(firstCount + 3)} items split no block in 0003`, async ({}, testInfo) => {
    for (const count of counts) {
      const pages = await renderPages(
        {
          template: 'invoice/transaction-details/0003',
          ...fields,
          memo: 'Memo starts\nMemo ends',
          items: makeItems(count),
        },
        testInfo.outputPath(String(count)),
      );

      const items = Array.from({ length: count }, (_, index) => String(index + 1));
      expect(pages.filter((page) => page.startsWith('Purchase Total'))).toEqual([]);
      expect(joinPages(pages, oldestBlocks, 'Order')).toEqual([...items, 'Your', 'Contact', 'Need', 'Memo']);
    }
  });
}
