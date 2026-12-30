import { expect, test } from '@playwright/test';

import { joinPages, makeItems, renderPages } from './page-breaks.ts';

const template = {
  template: 'invoice/yettel/0001',
  currency: 'HUF',
  invoiceNumber: 'WW-63',
  software: 'Example Ledger',
};

const blocks =
  /^Description Period .*$|^Item (\d+) starts\nsecond line\nthird line\nItem \1 ends\n1?[^]*?20,00$|^Total \d.*$/gm;

// The first page of the appendix holds about 12 of these items, so every block meets the end of a page.
for (const firstCount of [1, 9, 17]) {
  const counts = Array.from({ length: 8 }, (_, index) => firstCount + index);

  test(`appendices of ${String(firstCount)} to ${String(firstCount + 7)} items split no block`, async ({}, testInfo) => {
    for (const count of counts) {
      const sections = [{ phoneNumber: '0063', name: 'Tales', items: makeItems(count) }];
      const pages = await renderPages({ ...template, sections }, testInfo.outputPath(String(count)));
      const [first = '', ...appendix] = pages;

      expect(first).toContain(`1/${String(pages.length)}`);
      expect(
        joinPages(appendix, blocks, 'Description').filter((block) => /^(?:\d|no table header)/.test(block)),
      ).toEqual(Array.from({ length: count }, (_, index) => String(index + 1)));
      for (const [index, page] of appendix.entries()) {
        expect(page).toContain('Bill annex / Invoice Appendix');
        expect(page).toContain('WW-63');
        expect(page).toContain('Example Ledger');
        expect(page).toContain(`${String(index + 2)}/${String(pages.length)}`);
        // The name of the program is the last line, and no heading stands right above it.
        expect(page.split('\n').at(-2)).not.toMatch(/^(?:Tales|Mobile number|Telecom services|.* summary|Tax rate.*)$/);
      }
    }
  });
}

for (const field of ['notes', 'payerAddress', 'appendixNote', 'serviceNote', 'customerAddress']) {
  test(`${field} of several pages loses no line`, async ({}, testInfo) => {
    const lines = Array.from({ length: 200 }, (_, index) => `Line ${String(index + 1)}.`);
    const pages = await renderPages({ ...template, [field]: lines.join('\n') }, testInfo.outputPath(field));

    expect(pages.length).toBeGreaterThan(2);
    // The address of the customer stands on the first page and in the appendix.
    expect(pages.join('\n').match(/Line \d+\./g)).toEqual(field === 'customerAddress' ? [...lines, ...lines] : lines);
  });
}
