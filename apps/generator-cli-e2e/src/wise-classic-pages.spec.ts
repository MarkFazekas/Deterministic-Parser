import { expect, test } from '@playwright/test';

import { joinPages, makeItems, renderPages } from './page-breaks.ts';

const template = { template: 'invoice/wise-classic/0001', currency: 'USD' };
const bannerText = 'Send money abroad with Wise.';

async function renderItems(count: number, file: string, banner: boolean, terms = 'Pay soon.'): Promise<string[]> {
  const document = {
    ...template,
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

test('ordinary quantities stay on one line', async ({}, testInfo) => {
  const quantities = ['12345.75', '123456.78', '1234567'];
  const items = quantities.map((quantity) => ({ description: 'Screws', unitCost: '1', quantity }));
  const pages = await renderPages({ ...template, items }, testInfo.outputPath('quantities'));

  for (const line of ['12,345.75 $12,345.75', '123,456.78 $123,456.78', '1,234,567 $1,234,567.00']) {
    expect(pages.join('\n')).toContain(`$1.00 ${line}`);
  }
});

test('the number and the date stay with their labels after a long address', async ({}, testInfo) => {
  // Both meet the end of the first page.
  for (let lineCount = 22; lineCount < 34; lineCount += 1) {
    const clientAddress = Array.from({ length: lineCount }, () => 'Line').join('\n');
    const document = { ...template, clientAddress, invoiceNumber: 'INV-1', issueDate: '2026-12-27' };
    const pages = await renderPages(document, testInfo.outputPath(String(lineCount)));

    expect(pages.filter((page) => page.includes('INVOICE NUMBER\nINV-1'))).toHaveLength(1);
    expect(pages.filter((page) => page.includes('DATE OF ISSUE\n12/27/2026'))).toHaveLength(1);
  }
});

test('no line of the bank details is left alone on the next page', async ({}, testInfo) => {
  const items = Array.from({ length: 8 }, () => ({ description: 'Screws' }));
  const bank = { accountHolder: 'A', accountNumber: 'B', abaRoutingNumber: 'C', wireRoutingNumber: 'D' };
  const document = {
    ...template,
    settings: { banner: true },
    items,
    terms: 'One\nTwo',
    ...bank,
    otherBankDetails: 'E',
  };
  const pages = await renderPages(document, testInfo.outputPath('bank'));
  const lines = ['BANK ACCOUNT DETAILS', 'Account holder: A', 'Account number: B', 'ABA rtn: C', 'Wire rtn: D', 'E'];

  expect(pages.filter((page) => page.includes(lines.join('\n')))).toHaveLength(1);
});
