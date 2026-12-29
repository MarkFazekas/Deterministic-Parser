import { expect, test } from '@playwright/test';

import { joinPages, makeItems, renderPages } from './page-breaks.ts';

const template = {
  template: 'invoice/billzone/0001',
  currency: 'HUF',
  sellerName: 'Saddle & Spoke Ltd.',
  serviceName: 'billing.example.com',
};

const blocks =
  /^Description\n[\s\S]*?\(HUF\)$|^Item (\d+) starts[\s\S]*?Item \1 ends\n2 .*$|^VAT rate\n[\s\S]*?Invoice total [\s\S]*? HUF$/gm;

/** What every page has: the bottom with the seller and the service. */
function expectFrames(pages: readonly string[]): void {
  for (const page of pages) {
    expect(page).toContain('Service provider / Contractor billing.example.com');
    expect(page.match(/Saddle & Spoke Ltd\./g)?.length).toBeGreaterThan(0);
  }
}

// A page holds fewer than 24 of these items, so every block meets the end of a page.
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

for (const field of ['sellerAddress', 'customerAddress', 'comment']) {
  test(`a ${field} of several pages loses no line`, async ({}, testInfo) => {
    const lines = Array.from({ length: 150 }, (_, index) => `Line ${String(index + 1)}.`);
    const pages = await renderPages({ ...template, [field]: lines.join('\n') }, testInfo.outputPath(field));

    expect(pages.length).toBeGreaterThan(1);
    expect(new Set(pages.join('\n').match(/Line \d+\./g))).toEqual(new Set(lines));
  });
}
