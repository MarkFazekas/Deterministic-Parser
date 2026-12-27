import { expect, test } from '@playwright/test';

import { joinPages, makeItems, renderPages } from './page-breaks.ts';

const bannerText = 'Send money abroad with Wise.';

async function renderItems(count: number, file: string, banner: boolean, terms = 'Pay soon.'): Promise<string[]> {
  const document = {
    template: 'invoice/wise-classic/0001',
    currency: 'USD',
    settings: { banner },
    items: makeItems(count),
    terms,
    accountNumber: '000',
  };
  const pages = await renderPages(document, file);
  // The banner is the last text of every page.
  expect(pages.map((page) => page.endsWith(`\n${bannerText}`))).toEqual(pages.map(() => banner));
  const blocks =
    /^DESCRIPTION\nUNIT\nCOST\nQTY\/HR\nRATE AMOUNT$|^Item (\d+) starts\nsecond line\nthird line\nItem \1 ends\n\$10\.00 2 \$20\.00$|^SUBTOTAL [^]*\nINVOICE TOTAL\n\$.*$|^TERMS\nPay soon\.$|^BANK ACCOUNT DETAILS\nAccount number: 000$/gm;
  return joinPages(pages, blocks, 'DESCRIPTION');
}

function expectedBlocks(count: number): string[] {
  return [...Array.from({ length: count }, (_, index) => String(index + 1)), 'SUBTOTAL', 'TERMS', 'BANK'];
}

for (const banner of [false, true]) {
  const suffix = banner ? 'with the banner' : 'without the banner';

  // The first two pages hold fewer than 20 of these items, so every block meets the end of a page.
  for (const firstCount of [1, 6, 11, 16]) {
    const counts = Array.from({ length: 5 }, (_, index) => firstCount + index);

    test(`invoices of ${String(firstCount)} to ${String(firstCount + 4)} items split no block ${suffix}`, async ({}, testInfo) => {
      for (const count of counts) {
        const file = testInfo.outputPath(String(count));

        expect(await renderItems(count, file, banner)).toEqual(expectedBlocks(count));
      }
    });
  }

  test(`the bank details follow long terms without losing their heading ${suffix}`, async ({}, testInfo) => {
    // The bank details meet the end of the first page.
    for (let lineCount = 8; lineCount < 18; lineCount += 1) {
      const terms = 'Pay soon.\n'.repeat(lineCount);
      const file = testInfo.outputPath(String(lineCount));

      expect(await renderItems(1, file, banner, terms)).toEqual(expectedBlocks(1));
    }
  });

  test(`an invoice of 100 items splits no block ${suffix}`, async ({}, testInfo) => {
    expect(await renderItems(100, testInfo.outputPath('100'), banner)).toEqual(expectedBlocks(100));
  });
}
