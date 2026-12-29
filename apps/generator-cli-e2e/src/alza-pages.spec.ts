import { expect, test } from '@playwright/test';

import { joinPages, makeItems, renderPages } from './page-breaks.ts';

const template = {
  template: 'invoice/alza/0001',
  currency: 'HUF',
  documentNumber: 'BIRD-27-0417',
  paymentNote: 'Settled at the counter.',
  securityMark: 'SAMPLE0MARK0014',
};

const blocks =
  /^Code Description Qty\. Unit price Excl\. VAT VAT VAT% Price Warr\. \(m\)$|^Item (\d+) starts\nsecond line\nthird line\nItem \1 ends\n2 10,00 20,00 .*$|^Total: \d[^]*?\nSettled at the counter\.$/gm;

// The first page holds fewer than 14 of these items, so every block meets the end of a page.
for (const firstCount of [1, 8]) {
  const counts = Array.from({ length: 7 }, (_, index) => firstCount + index);

  test(`invoices of ${String(firstCount)} to ${String(firstCount + 6)} items split no block`, async ({}, testInfo) => {
    for (const count of counts) {
      const items = makeItems(count).map((item) => ({ ...item, unitCost: undefined, unitPrice: '10' }));
      const pages = await renderPages({ ...template, items }, testInfo.outputPath(String(count)));

      // At least one item goes along with the totals, so they never stand on a page alone.
      expect(joinPages(pages, blocks, 'Code')).toEqual([
        ...Array.from({ length: count }, (_, index) => String(index + 1)),
        'Total:',
      ]);
      expect(pages.filter((page) => !page.includes('SAMPLE0MARK0014'))).toEqual([]);
    }
  });
}

test('offers and terms that do not fit below the rest start a new page', async ({}, testInfo) => {
  const offers = Array.from({ length: 24 }, (_, index) => ({ service: `visit ${String(index + 1)}` }));
  const terms = Array.from({ length: 50 }, (_, index) => `Rule ${String(index + 1)}.`).join('\n');
  const document = { ...template, items: makeItems(3).map(() => ({ unitPrice: '10' })), note: 'x', offers, terms };
  const [first = '', second = '', third = '', ...others] = await renderPages(document, testInfo.outputPath('offers'));

  expect(others).toEqual([]);
  expect(first).toContain('Settled at the counter.');
  expect(first).not.toContain('Services that you forgot to buy');
  expect(second.match(/- visit \d+/g)).toHaveLength(24);
  expect(second).not.toContain('Rule');
  expect(third.match(/Rule \d+\./g)).toHaveLength(50);
});

for (const field of ['customerStreet', 'productIdentifiers', 'terms']) {
  test(`a ${field} of several pages loses no line`, async ({}, testInfo) => {
    const lines = Array.from({ length: 150 }, (_, index) => `Line ${String(index + 1)}.`);
    const pages = await renderPages({ ...template, [field]: lines.join('\n') }, testInfo.outputPath(field));

    expect(pages.length).toBeGreaterThan(2);
    expect(pages.join('\n').match(/Line \d+\./g)).toEqual(lines);
    expect(pages.filter((page) => !page.includes('SAMPLE0MARK0014'))).toEqual([]);
  });
}
