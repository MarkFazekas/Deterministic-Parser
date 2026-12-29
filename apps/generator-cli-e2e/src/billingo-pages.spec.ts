import { expect, test } from '@playwright/test';

import { joinPages, makeItems, renderPages } from './page-breaks.ts';

const template = {
  template: 'invoice/billingo/0001',
  currency: 'HUF',
  documentNumber: 'RP-2028-316',
  sellerName: 'Riverside',
  legalNote: 'Printed with care.',
  serviceNote: 'Example Billing prints it.',
};

const blocks =
  /^DESCRIPTION .* TOTAL$|^Item (\d+) starts\nsecond line\nthird line\nItem \1 ends\n2 10 Ft .*\nnote of \1$|^NET TOTAL: .*\n0% VAT: .*\nTOTAL DUE: .* Ft$/gm;

/** What every page has: its number, the title and the bottom. */
function expectFrames(pages: readonly string[]): void {
  for (const [index, page] of pages.entries()) {
    expect(page).toContain(`${String(index + 1)}/${String(pages.length)} Page`);
    expect(page).toContain('Invoice\nRP-2028-316\n');
    expect(page).toContain('Printed with care.');
    expect(page).toContain('Example Billing prints it.');
  }
}

// The first two pages hold fewer than 14 of these items, so every block meets the end of a page.
for (const firstCount of [1, 8]) {
  const counts = Array.from({ length: 7 }, (_, index) => firstCount + index);

  test(`invoices of ${String(firstCount)} to ${String(firstCount + 6)} items split no block`, async ({}, testInfo) => {
    for (const count of counts) {
      const items = makeItems(count).map((item, index) => ({ ...item, note: `note of ${String(index + 1)}` }));
      const pages = await renderPages({ ...template, items }, testInfo.outputPath(String(count)));

      // At least one item goes along with the totals, so they never stand on a page alone.
      expect(joinPages(pages, blocks, 'DESCRIPTION')).toEqual([
        ...Array.from({ length: count }, (_, index) => String(index + 1)),
        'NET',
      ]);
      expectFrames(pages);
    }
  });
}

for (const field of ['customerAddress', 'comment']) {
  test(`a ${field} of several pages loses no line`, async ({}, testInfo) => {
    const lines = Array.from({ length: 150 }, (_, index) => `Line ${String(index + 1)}.`);
    const pages = await renderPages({ ...template, [field]: lines.join('\n') }, testInfo.outputPath(field));

    expect(pages.length).toBeGreaterThan(2);
    expect(pages.join('\n').match(/Line \d+\./g)).toEqual(lines);
    expectFrames(pages);
  });
}
