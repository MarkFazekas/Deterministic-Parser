import { expect, test } from '@playwright/test';

import { joinPages, makeItems, renderPages } from './page-breaks.ts';

async function renderItems(count: number, file: string, terms = 'Pay soon.'): Promise<string[]> {
  const texts = { terms, bankDetails: 'Account 000' };
  const document = { template: 'invoice/wise-web/0001', currency: 'USD', items: makeItems(count), ...texts };
  const pages = await renderPages(document, file);
  const blocks =
    /^Description Unit cost QTY Amount$|^Item (\d+) starts\nsecond line\nthird line\nItem \1 ends\n10 2 20$|^TERMS\nPay soon\.$|^SUBTOTAL [^]*\nINVOICE TOTAL\nUS\$ .*$|^BANK ACCOUNT DETAILS\nAccount 000$/gm;
  return joinPages(pages, blocks, 'Description');
}

function expectedBlocks(count: number): string[] {
  return [...Array.from({ length: count }, (_, index) => String(index + 1)), 'TERMS', 'SUBTOTAL', 'BANK'];
}

// The first two pages hold fewer than 50 of these items, so every block meets the end of a page.
for (const firstCount of [1, 11, 21, 31, 41]) {
  const counts = Array.from({ length: 10 }, (_, index) => firstCount + index);

  test(`invoices of ${String(firstCount)} to ${String(firstCount + 9)} items split no block`, async ({}, testInfo) => {
    for (const count of counts) {
      const file = testInfo.outputPath(String(count));

      expect(await renderItems(count, file)).toEqual(expectedBlocks(count));
    }
  });
}

test('the bank details follow long terms without losing their heading', async ({}, testInfo) => {
  // The bank details meet the end of the first page.
  for (let lineCount = 28; lineCount < 38; lineCount += 1) {
    const terms = 'Pay soon.\n'.repeat(lineCount);
    const file = testInfo.outputPath(String(lineCount));

    expect(await renderItems(1, file, terms)).toEqual(expectedBlocks(1));
  }
});

test('an invoice of 200 items splits no block', async ({}, testInfo) => {
  expect(await renderItems(200, testInfo.outputPath('200'))).toEqual(expectedBlocks(200));
});
