import { expect, test } from '@playwright/test';

import { joinPages, makeItems, renderPages } from './page-breaks.ts';

const template = { template: 'invoice/netfone/0001', currency: 'HUF', customerNumber: '700063' };

/** Puts three items into each section, every other of which starts a contract and a phone number. */
function makeSections(count: number): object[] {
  const items = makeItems(count);
  return Array.from({ length: Math.ceil(count / 3) }, (_, index) => ({
    ...(index % 2 === 0 && { contractNumber: `LF-${String(index)}`, phoneNumber: `00${String(index)}` }),
    name: `Group ${String(index)}`,
    items: items.slice(index * 3, index * 3 + 3),
  }));
}

const blocks =
  /^Description VAT .*$|^Item (\d+) starts\nsecond line\nthird line\nItem \1 ends\n0 2 10 20 0 20$|^Total \d[^]*?^To be paid: .*$/gm;

// The first page holds fewer than 14 of these items, so every block meets the end of a page.
for (const firstCount of [6, 14, 22]) {
  const counts = Array.from({ length: 8 }, (_, index) => firstCount + index);

  test(`invoices of ${String(firstCount)} to ${String(firstCount + 7)} items split no block`, async ({}, testInfo) => {
    for (const count of counts) {
      const document = { ...template, sections: makeSections(count) };
      const pages = await renderPages(document, testInfo.outputPath(String(count)));

      // At least one item goes along with the totals, so they never stand on a page alone.
      expect(joinPages(pages, blocks, 'Description')).toEqual([
        ...Array.from({ length: count }, (_, index) => String(index + 1)),
        'Total',
      ]);
      for (const [index, page] of pages.entries()) {
        expect(page).toContain('Description VAT');
        expect(page).toContain(`page ${String(index + 1)}/${String(pages.length)}`);
        expect(page).toContain('Customer number: 700063');
        // A heading stays with the item below it, and a subtotal with the one above it.
        const rows = page.slice(page.indexOf('Description VAT')).split('\n');
        expect(rows[1]).not.toContain('total');
        expect(rows.at(-1)).not.toMatch(/^(?:Contract (?!.* total )|Phone number|Group)/);
      }
    }
  });
}

for (const field of ['sellerAddress', 'mailingAddress', 'notice', 'legalNotes']) {
  test(`a ${field} of several pages loses no line`, async ({}, testInfo) => {
    const lines = Array.from({ length: 400 }, (_, index) => `Line ${String(index + 1)}.`);
    const pages = await renderPages({ ...template, [field]: lines.join('\n') }, testInfo.outputPath(field));

    expect(pages.length).toBeGreaterThan(2);
    expect(pages.join('\n').match(/Line \d+\./g)).toEqual(lines);
    expect(pages.filter((page) => !page.includes('Customer number: 700063'))).toEqual([]);
  });
}
