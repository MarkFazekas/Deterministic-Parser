import { expect, test } from '@playwright/test';

import { joinPages, makeItems, renderPages } from './page-breaks.ts';

const fields = {
  currency: 'HUF',
  documentNumber: 'RP-2028-316',
  sellerName: 'Riverside',
  legalNote: 'Printed with care.',
  serviceNote: 'Example Billing prints it.',
};

const looks = [
  { name: '0001', letters: 'sans', settings: {}, title: 'Invoice', pageWord: 'Page' },
  { name: '0002', letters: 'sans', settings: {}, title: 'INVOICE', pageWord: 'PAGE' },
  { name: '0002', letters: 'serif', settings: { design: 'serif' }, title: 'INVOICE', pageWord: 'PAGE' },
  { name: '0003', letters: 'sans', settings: {}, title: 'ELECTRONIC INVOICE', pageWord: 'PAGE' },
];

const blocks =
  /^DESCRIPTION .* TOTAL$|^Item (\d+) starts\nsecond line\nthird line\nItem \1 ends\n2 10 Ft .*\nnote of \1$|^NET TOTAL: .*\n0% VAT: .*\nTOTAL DUE: .* Ft$/gm;

for (const { name, letters, settings, title, pageWord } of looks) {
  const template = { ...fields, template: `invoice/billingo/${name}`, settings };

  /** What every page has: its number, the title and the bottom. */
  const expectFrames = (pages: readonly string[]): void => {
    for (const [index, page] of pages.entries()) {
      expect(page).toContain(`${String(index + 1)}/${String(pages.length)} ${pageWord}`);
      expect(page).toContain(`${title}\nRP-2028-316\n`);
      expect(page).toContain('Printed with care.');
      expect(page).toContain('Example Billing prints it.');
    }
  };

  test.describe(`${name} ${letters}`, () => {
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
          expect(pages.filter((page) => page.includes('NET TOTAL:') && !/^note of /m.test(page))).toEqual([]);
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
  });
}
