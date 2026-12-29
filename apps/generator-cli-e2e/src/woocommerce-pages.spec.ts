import { expect, test } from '@playwright/test';

import { renderPages } from './page-breaks.ts';

const wholeItem = /^Item (\d+) starts.*\nsecond line\nthird line\nItem \1 ends$/gm;
const totals = /^Subtotal .*\nTotal .*$/m;
const footer = /^Bank Details\nfirst account\nsecond account$/m;

/** The complete blocks of a page. A split one is missing. */
function findBlocks(page: string): string[] {
  return [
    ...Array.from(page.matchAll(wholeItem), ([, item = '']) => item),
    ...(totals.test(page) ? ['totals'] : []),
    ...(footer.test(page) ? ['footer'] : []),
  ];
}

// The first two pages hold fewer than 21 of these items, so every block meets the end of a page.
for (const firstCount of [1, 8, 15]) {
  const counts = Array.from({ length: 7 }, (_, index) => firstCount + index);

  test(`invoices of ${String(firstCount)} to ${String(firstCount + 6)} items split no block`, async ({}, testInfo) => {
    for (const count of counts) {
      const numbers = Array.from({ length: count }, (_, index) => String(index + 1));
      const document = {
        template: 'invoice/woocommerce/0001',
        currency: 'USD',
        items: numbers.map((id) => ({
          description: `Item ${id} starts\nsecond line\nthird line\nItem ${id} ends`,
          price: '10',
        })),
        footerHeading: 'Bank Details',
        footerText: 'first account\nsecond account',
      };

      const pages = await renderPages(document, testInfo.outputPath(String(count)));

      expect(pages.flatMap((page) => findBlocks(page))).toEqual([...numbers, 'totals', 'footer']);
      // The header of the table is repeated above items, and only there.
      expect(pages.map((page) => page.includes('Product Quantity Price'))).toEqual(
        pages.map((page) => /^Item \d+ starts/m.test(page)),
      );
    }
  });
}

for (const field of ['customerAddress', 'footerText']) {
  test(`a ${field} of several pages loses no line`, async ({}, testInfo) => {
    const lines = Array.from({ length: 150 }, (_, index) => `Line ${String(index + 1)}.`);
    const document = { template: 'invoice/woocommerce/0001', currency: 'USD', [field]: lines.join('\n') };
    const pages = await renderPages(document, testInfo.outputPath(field));

    expect(pages.length).toBeGreaterThan(2);
    expect(pages.join('\n').match(/Line \d+\./g)).toEqual(lines);
  });
}
