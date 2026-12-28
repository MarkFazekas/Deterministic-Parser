import { expect, test } from '@playwright/test';

import { joinPages, makeItems, renderPages } from './page-breaks.ts';

const template = { template: 'invoice/shift-network/0001', currency: 'USD' };

// The sum of the items has to stay with the last one.
const blocks =
  /^Qty Description Unit Price Total$|^2 Item (\d+) starts\nsecond line\nthird line\nItem \1 ends\n\$10\.00 \$20\.00(?:\nTotal Purchases \$.*)?$|^Payments Made\nTotal Payments & Adjustments \$0\.00$|^Current \$.*\nOutstanding Balance \$.*\nBalance Due Now \$.*$/gm;

function expectedBlocks(count: number): string[] {
  return [...Array.from({ length: count }, (_, index) => String(index + 1)), 'Payments', 'Current'];
}

// The first two pages hold fewer than 28 of these items, so every block meets the end of a page.
for (const firstCount of [1, 8, 15, 22]) {
  const counts = Array.from({ length: 7 }, (_, index) => firstCount + index);

  test(`invoices of ${String(firstCount)} to ${String(firstCount + 6)} items split no block`, async ({}, testInfo) => {
    for (const count of counts) {
      const pages = await renderPages({ ...template, items: makeItems(count) }, testInfo.outputPath(String(count)));

      expect(pages.filter((page) => page.startsWith('Total Purchases'))).toEqual([]);
      expect(joinPages(pages, blocks, 'Qty')).toEqual(expectedBlocks(count));
    }
  });
}

test('payments of several pages lose no row, repeat their heading and keep their sum', async ({}, testInfo) => {
  const payments = Array.from({ length: 150 }, (_, index) => ({
    method: `Payment ${String(index + 1)}.`,
    amount: '1',
  }));
  const pages = await renderPages({ ...template, payments }, testInfo.outputPath('payments'));

  expect(pages.length).toBeGreaterThan(2);
  expect(pages.slice(1).filter((page) => !page.startsWith('Payments Made\nPayment '))).toEqual([]);
  expect(pages.flatMap((page) => page.match(/^Payment \d+\. \$1\.00$/gm) ?? [])).toEqual(
    payments.map(({ method }) => `${method} $1.00`),
  );
  expect(pages.join('\n')).toContain('Payment 150. $1.00\nTotal Payments & Adjustments $150.00');
});
