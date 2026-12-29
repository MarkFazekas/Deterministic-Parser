import { expect, test } from '@playwright/test';

import { joinPages, makeItems, renderPages } from './page-breaks.ts';

const template = { template: 'invoice/terms-and-notes/0001', currency: 'USD', discount: '5', terms: 'Paid by card.' };

const blocks =
  /^ITEM NAME PRICE QTY SUBTOTAL$|^Item (\d+) starts\nsecond line\nthird line\nItem \1 ends\n\$10\.00 2 \$20\.00$|^Subtotal .*\nDiscount .*\nTotal .*\nAmount Paid .*$|^Terms & Notes\nPaid by card\.$/gm;

function expectedBlocks(count: number): string[] {
  return [...Array.from({ length: count }, (_, index) => String(index + 1)), 'Subtotal', 'Terms'];
}

// The first two pages hold fewer than 18 of these items, so every block meets the end of a page.
for (const firstCount of [1, 7, 13]) {
  const counts = Array.from({ length: 6 }, (_, index) => firstCount + index);

  test(`receipts of ${String(firstCount)} to ${String(firstCount + 5)} items split no block`, async ({}, testInfo) => {
    for (const count of counts) {
      const pages = await renderPages({ ...template, items: makeItems(count) }, testInfo.outputPath(String(count)));

      expect(joinPages(pages, blocks, 'ITEM')).toEqual(expectedBlocks(count));
    }
  });
}

test('terms of several pages lose no line', async ({}, testInfo) => {
  const lines = Array.from({ length: 150 }, (_, index) => `Rule ${String(index + 1)}.`);
  const items = makeItems(1);
  const pages = await renderPages({ ...template, items, terms: lines.join('\n') }, testInfo.outputPath('terms'));

  expect(pages.length).toBeGreaterThan(2);
  expect(pages.flatMap((page) => page.split('\n')).filter((line) => line.startsWith('Rule'))).toEqual(lines);
});
