import { expect, test } from '@playwright/test';

import { joinPages, makeItems, renderPages } from './page-breaks.ts';

const template = {
  template: 'invoice/billsoft/0001',
  currency: 'HUF',
  documentNumber: 'TCW/2027-000417',
  sellerName: 'Tidewater Clock Workshop Ltd.',
  softwareNote: 'Example Billing',
};

const blocks =
  /^Quantity Disc\. % .*$|^Item (\d+) starts[\s\S]*?Item \1 ends\n2\.00 .*$|^VAT % Net VAT Gross$[\s\S]*?^say .*$/gm;

/** Checks that every page has the head, and the foot with the number of the page within its copy. */
function expectFrames(pages: readonly string[], copyLine: string): void {
  for (const [index, page] of pages.entries()) {
    expect(page).toContain('Tidewater Clock Workshop Ltd.');
    expect(page.match(/TCW\/2027-000417/g)).toHaveLength(2);
    expect(page).toContain(`${String(index + 1)} / ${String(pages.length)}`);
    expect(page).toContain(copyLine);
  }
}

// A page holds fewer than 12 of these items, so every block meets the end of a page.
for (const firstCount of [6, 14, 22]) {
  const counts = Array.from({ length: 8 }, (_, index) => firstCount + index);

  test(`invoices of ${String(firstCount)} to ${String(firstCount + 7)} items split no block`, async ({}, testInfo) => {
    for (const count of counts) {
      const pages = await renderPages({ ...template, items: makeItems(count) }, testInfo.outputPath(String(count)));
      const original = pages.slice(0, pages.length / 2);
      const copy = pages.slice(pages.length / 2);

      for (const half of [original, copy]) {
        expect(joinPages(half, blocks, 'Quantity')).toEqual([
          ...Array.from({ length: count }, (_, index) => String(index + 1)),
          'VAT',
        ]);
      }
      expectFrames(original, 'Copy 1, issued in 2 copies');
      expectFrames(copy, 'Copy 2 (duplicate), issued in 2 copies');
      expect(original.join('\n')).not.toContain('Certified copy');
      expect(copy.every((page) => page.includes('Certified copy'))).toBe(true);
    }
  });
}

test('a proforma has no copy and counts its own pages', async ({}, testInfo) => {
  const settings = { kind: 'proforma' };
  const pages = await renderPages({ ...template, settings, items: makeItems(20) }, testInfo.outputPath('proforma'));

  expect(pages.length).toBeGreaterThan(1);
  expectFrames(pages, 'Copy 1, issued in 1 copy');
});

for (const field of ['sellerAddress', 'customerAddress']) {
  test(`a ${field} of several pages loses no line`, async ({}, testInfo) => {
    const lines = Array.from({ length: 150 }, (_, index) => `Line ${String(index + 1)}.`);
    const pages = await renderPages({ ...template, [field]: lines.join('\n') }, testInfo.outputPath(field));

    expect(pages.length).toBeGreaterThan(2);
    expect(new Set(pages.join('\n').match(/Line \d+\./g))).toEqual(new Set(lines));
  });
}
