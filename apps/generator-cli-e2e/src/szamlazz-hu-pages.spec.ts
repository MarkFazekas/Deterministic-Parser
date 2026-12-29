import { expect, test } from '@playwright/test';

import { joinPages, makeItems, renderPages } from './page-breaks.ts';

const template = {
  template: 'invoice/szamlazz-hu/0001',
  currency: 'HUF',
  sellerName: 'Brightwater',
  sellerMailingAddress: 'Mailbox 14',
  documentNumber: 'BW-2027-417',
  serviceNote: 'Made by Example Billing.',
};

const blocks =
  /^Description Qty\. Unit price Net price VAT VAT value Gross price$|^Item (\d+) starts\nsecond line\nthird line\nItem \1 ends\n2 10 20 .*\nnote of \1$|^Total: \d.*\nVAT .*\nTotal:\n.* Ft\nThe invoice is valid without signature and stamp!$/gm;

/** What every page has: the number of the page, the top with the seller and the title, and the bottom. */
function expectFrames(pages: readonly string[]): void {
  for (const [index, page] of pages.entries()) {
    expect(page).toContain(`Page ${String(index + 1)}/${String(pages.length)}`);
    expect(page).toContain('B Brightwater\nINVOICE\nNumber: BW-2027-417\n');
    expect(page.trimEnd()).toMatch(/\nMail to: Mailbox 14\nMade by Example Billing\.$/);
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
      expect(joinPages(pages, blocks, 'Description')).toEqual([
        ...Array.from({ length: count }, (_, index) => String(index + 1)),
        'Total:',
      ]);
      expectFrames(pages);
    }
  });
}

for (const field of ['customerAddress', 'comment']) {
  test(`a ${field} of several pages loses no line`, async ({}, testInfo) => {
    const lines = Array.from({ length: 150 }, (_, index) => `Line ${String(index + 1)}.`);
    const pages = await renderPages({ ...template, [field]: lines.join('\n') }, testInfo.outputPath(field));

    expect(pages.length).toBeGreaterThan(3);
    expect(pages.join('\n').match(/Line \d+\./g)).toEqual(lines);
    expectFrames(pages);
  });
}
