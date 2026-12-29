import { expect, test } from '@playwright/test';

import { joinPages, makeItems, renderPages } from './page-breaks.ts';

const template = {
  template: 'invoice/nav-online/0001',
  currency: 'HUF',
  sellerName: 'Tandem',
  documentNumber: 'TK-2027-58',
  serviceNote: 'Example Billing',
};

const blocks =
  /^Item name Quantity .*$|^Item (\d+) starts .*\nsecond line\nthird line\nItem \1 ends\nnote of \1$|^Invoice summary:\nNet invoice value .* HUF\n(?:.*\n)*?Amount payable:\n.* HUF$/gm;

/** What every page has: the top with the title, and the bottom with the number of the page. */
function expectFrames(pages: readonly string[]): void {
  for (const [index, page] of pages.entries()) {
    expect(page).toContain('INVOICE\nNumber: TK-2027-58\n');
    expect(page).toContain('Made with: Example Billing');
    expect(page).toContain(`Page number: ${String(index + 1)}/${String(pages.length)}`);
  }
}

// The first two pages hold fewer than 14 of these items, so every block meets the end of a page.
for (const firstCount of [1, 8]) {
  const counts = Array.from({ length: 7 }, (_, index) => firstCount + index);

  test(`invoices of ${String(firstCount)} to ${String(firstCount + 6)} items split no block`, async ({}, testInfo) => {
    for (const count of counts) {
      const items = makeItems(count).map((item, index) => ({ ...item, note: `note of ${String(index + 1)}` }));
      const pages = await renderPages({ ...template, items }, testInfo.outputPath(String(count)));

      expect(joinPages(pages, blocks, 'Item')).toEqual([
        ...Array.from({ length: count }, (_, index) => String(index + 1)),
        'Invoice',
      ]);
      expectFrames(pages);
    }
  });
}

for (const field of ['sellerAddress', 'customerAddress']) {
  test(`a ${field} of several pages loses no line`, async ({}, testInfo) => {
    const lines = Array.from({ length: 150 }, (_, index) => `Line ${String(index + 1)}.`);
    const pages = await renderPages({ ...template, [field]: lines.join('\n') }, testInfo.outputPath(field));

    expect(pages.length).toBeGreaterThan(2);
    expect(pages.join('\n').match(/Line \d+\./g)).toEqual(lines);
    expectFrames(pages);
  });
}
