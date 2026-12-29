import { expect, test } from '@playwright/test';

import { renderPages } from './page-breaks.ts';

/** An item with its later payments. */
const wholeItem = /^Item (\d+) starts\nsecond line\nthird line\nItem \1 ends\nNote \1\n.*\nLater \1 .*$/gm;
const totals = /^Subtotal: .*\nSales tax .*\nTotal: .*$/m;
const lastLines = /^Contact support: .*\nClick here .*\nYour order was .*$/m;

/** The complete blocks of a page. A split one is missing. */
function findBlocks(page: string): string[] {
  return [
    ...Array.from(page.matchAll(wholeItem), ([, item = '']) => item),
    ...(totals.test(page) ? ['totals'] : []),
    ...(lastLines.test(page) ? ['last lines'] : []),
  ];
}

// The first two pages hold fewer than 20 of these items, so every block meets the end of a page.
for (const firstCount of [1, 8, 15]) {
  const counts = Array.from({ length: 7 }, (_, index) => firstCount + index);

  test(`invoices of ${String(firstCount)} to ${String(firstCount + 6)} items split no block`, async ({}, testInfo) => {
    for (const count of counts) {
      const numbers = Array.from({ length: count }, (_, index) => String(index + 1));
      const items = numbers.map((id) => ({
        description: `Item ${id} starts\nsecond line\nthird line\nItem ${id} ends`,
        note: `Note ${id}`,
        price: '10',
        laterPayment: `Later ${id}`,
        laterPrice: '5',
      }));
      const document = {
        template: 'invoice/thrivecart/0001',
        currency: 'USD',
        items,
        taxRate: '10',
        supportContact: 'help@example.com',
      };

      const pages = await renderPages(document, testInfo.outputPath(String(count)));

      expect(pages.flatMap((page) => findBlocks(page))).toEqual([...numbers, 'totals', 'last lines']);
      expect(pages.map((page) => /Page \d+ of \d+/.exec(page)?.[0])).toEqual(
        pages.map((_, index) => `Page ${String(index + 1)} of ${String(pages.length)}`),
      );
      // The header of the table is repeated above items, and only there.
      expect(pages.map((page) => page.includes('Description Total'))).toEqual(
        pages.map((page) => /^Item \d+ starts$/m.test(page)),
      );
    }
  });
}

test('a buyer of several pages loses no line', async ({}, testInfo) => {
  const lines = Array.from({ length: 150 }, (_, index) => `Line ${String(index + 1)}.`);
  const document = { template: 'invoice/thrivecart/0001', currency: 'USD', customerAddress: lines.join('\n') };
  const pages = await renderPages(document, testInfo.outputPath('buyer'));

  expect(pages.length).toBeGreaterThan(2);
  expect(pages.join('\n').match(/Line \d+\./g)).toEqual(lines);
});
