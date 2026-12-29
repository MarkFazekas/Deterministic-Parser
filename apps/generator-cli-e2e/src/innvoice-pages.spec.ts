import { expect, test } from '@playwright/test';

import { joinPages, makeItems, renderPages } from './page-breaks.ts';

const template = {
  template: 'invoice/innvoice/0001',
  currency: 'HUF',
  documentNumber: '2027/000417',
  softwareNote: 'Example Billing',
};

const blocks =
  /^Description Quantity [\s\S]*?^Gross\nvalue$|^Item (\d+) starts[\s\S]*?^Item \1 ends\n2 .*$|^VAT Net value VAT value Gross value$[\s\S]*?^Payable$[\s\S]*? Ft$/gm;

/** Checks that every page has the bottom with its number. */
function expectFrames(pages: readonly string[]): void {
  for (const [index, page] of pages.entries()) {
    expect(page).toContain('Example Billing');
    expect(page).toContain(`${String(index + 1)}/${String(pages.length)}`);
  }
}

// A page holds fewer than 14 of these items, so every block meets the end of a page.
for (const firstCount of [6, 14, 22]) {
  const counts = Array.from({ length: 8 }, (_, index) => firstCount + index);

  test(`invoices of ${String(firstCount)} to ${String(firstCount + 7)} items split no block`, async ({}, testInfo) => {
    for (const count of counts) {
      const pages = await renderPages({ ...template, items: makeItems(count) }, testInfo.outputPath(String(count)));

      expect(joinPages(pages, blocks, 'Description')).toEqual([
        ...Array.from({ length: count }, (_, index) => String(index + 1)),
        'VAT',
      ]);
      expectFrames(pages);
    }
  });
}

for (const field of ['sellerAddress', 'customerAddress', 'note']) {
  test(`a ${field} of several pages loses no line`, async ({}, testInfo) => {
    const lines = Array.from({ length: 200 }, (_, index) => `Line ${String(index + 1)}.`);
    const pages = await renderPages({ ...template, [field]: lines.join('\n') }, testInfo.outputPath(field));

    expect(pages.length).toBeGreaterThan(2);
    expect(new Set(pages.join('\n').match(/Line \d+\./g))).toEqual(new Set(lines));
    expectFrames(pages);
  });
}
