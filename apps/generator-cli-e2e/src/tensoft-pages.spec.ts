import { expect, test } from '@playwright/test';

import { joinPages, makeItems, renderPages } from './page-breaks.ts';

const template = {
  template: 'invoice/tensoft/0001',
  currency: 'HUF',
  documentNumber: '8614/2027',
  softwareNote: 'Example Billing',
};

const blocks =
  /^Payment method [\s\S]*?^Quantity .*$|^Item (\d+) starts[\s\S]*?^Item \1 ends\n2\.00 .*$|^Sum\/Total: [\s\S]*?^Payable: .*$/gm;

// A page holds fewer than 13 of these items, so every block meets the end of a page.
for (const firstCount of [6, 14, 22]) {
  const counts = Array.from({ length: 8 }, (_, index) => firstCount + index);

  test(`invoices of ${String(firstCount)} to ${String(firstCount + 7)} items split no block`, async ({}, testInfo) => {
    for (const count of counts) {
      const pages = await renderPages({ ...template, items: makeItems(count) }, testInfo.outputPath(String(count)));

      expect(joinPages(pages, blocks, 'Payment')).toEqual([
        ...Array.from({ length: count }, (_, index) => String(index + 1)),
        'Sum/Total:',
      ]);
      for (const page of pages) {
        expect(page).toContain('8614/2027');
        expect(page).toContain('Example Billing');
      }
    }
  });
}

for (const field of ['sellerAddress', 'customerAddress', 'note']) {
  test(`a ${field} of several pages loses no line`, async ({}, testInfo) => {
    const lines = Array.from({ length: 200 }, (_, index) => `Line ${String(index + 1)}.`);
    const pages = await renderPages({ ...template, [field]: lines.join('\n') }, testInfo.outputPath(field));

    expect(pages.length).toBeGreaterThan(2);
    expect(new Set(pages.join('\n').match(/Line \d+\./g))).toEqual(new Set(lines));
    expect(pages.every((page) => page.includes('Example Billing'))).toBe(true);
  });
}
