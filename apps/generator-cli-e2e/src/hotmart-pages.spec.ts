import { expect, test } from '@playwright/test';

import { joinPages, makeItems, renderPages } from './page-breaks.ts';

const template = { template: 'invoice/hotmart/0001', currency: 'EUR' };

const blocks =
  /^# Item Quantity Unit Price Total$|^\d+ Item (\d+) starts\nsecond line\nthird line\nItem \1 ends\n2 € 10\.00 € 20\.00$|^Subtotal .*\nVAT Total .*\nInstallment fee .*\nAmount is paid in full .*$/gm;

function expectedBlocks(count: number): string[] {
  return [...Array.from({ length: count }, (_, index) => String(index + 1)), 'Subtotal'];
}

// The first two pages hold fewer than 20 of these items, so every block meets the end of a page.
for (const firstCount of [1, 8, 15]) {
  const counts = Array.from({ length: 7 }, (_, index) => firstCount + index);

  test(`invoices of ${String(firstCount)} to ${String(firstCount + 6)} items split no block`, async ({}, testInfo) => {
    for (const count of counts) {
      const pages = await renderPages({ ...template, items: makeItems(count) }, testInfo.outputPath(String(count)));

      expect(joinPages(pages, blocks, '#').filter((block) => block !== '#')).toEqual(expectedBlocks(count));
    }
  });
}

test('a note of several pages loses no line', async ({}, testInfo) => {
  const lines = Array.from({ length: 200 }, (_, index) => `Note ${String(index + 1)}.`);
  const pages = await renderPages({ ...template, taxNote: lines.join('\n') }, testInfo.outputPath('note'));

  expect(pages.length).toBeGreaterThan(2);
  expect(pages.flatMap((page) => page.split('\n')).filter((line) => /^(?:\* )?Note/.test(line))).toEqual(
    lines.map((line, index) => (index === 0 ? `* ${line}` : line)),
  );
});
