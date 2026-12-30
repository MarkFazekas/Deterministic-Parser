import { expect, test } from '@playwright/test';

import { joinPages, makeItems, renderPages } from './page-breaks.ts';

const template = {
  template: 'invoice/dhl-duty/0001',
  currency: 'HUF',
  invoiceNumber: 'LMP-27-0063',
  issueNote: 'Example issue',
};

/** What stays whole. The item captures its number. */
const blocks = new RegExp(
  [
    '^Name of charge Unit .*$',
    String.raw`^Item (\d+) starts[\s\S]*?^Item \1 ends$`,
    '^Total: .*$',
    String.raw`^Public charge details[\s\S]*?^Total payable .*$`,
    String.raw`^Payment terms:[\s\S]*?HUF .*$`,
  ].join('|'),
  'gm',
);

/** Checks that every page has its number. */
function expectNumbers(pages: readonly string[]): void {
  for (const [index, page] of pages.entries()) {
    expect(page).toContain(`Page ${String(index + 1)} of ${String(pages.length)}`);
  }
}

// The first page holds fewer than 11 of these items and the next one fewer than 17, so every block meets the end of a page.
for (const firstCount of [1, 9, 17]) {
  const counts = Array.from({ length: 8 }, (_, index) => firstCount + index);

  test(`invoices of ${String(firstCount)} to ${String(firstCount + 7)} items split no block`, async ({}, testInfo) => {
    for (const count of counts) {
      const pages = await renderPages({ ...template, items: makeItems(count) }, testInfo.outputPath(String(count)));

      expect(joinPages(pages, blocks, 'Name')).toEqual([
        ...Array.from({ length: count }, (_, index) => String(index + 1)),
        'Total:',
        'Public',
        'Payment',
      ]);
      expectNumbers(pages);
    }
  });
}

for (const field of ['sellerAddress', 'consigneeAddress', 'remarks']) {
  test(`a ${field} of several pages loses no line`, async ({}, testInfo) => {
    const lines = Array.from({ length: 200 }, (_, index) => `Line ${String(index + 1)}.`);
    const pages = await renderPages({ ...template, [field]: lines.join('\n') }, testInfo.outputPath(field));

    expect(pages.length).toBeGreaterThan(2);
    expect(new Set(pages.join('\n').match(/Line \d+\./g))).toEqual(new Set(lines));
    expectNumbers(pages);
  });
}
