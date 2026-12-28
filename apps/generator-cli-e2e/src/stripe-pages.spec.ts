import { expect, test } from '@playwright/test';

import { joinPages, makeItems, renderPages } from './page-breaks.ts';

const base = { currency: 'USD', invoiceNumber: 'A1' };
const blocks =
  /^Description Qty Unit price Amount$|^Item (\d+) starts\nsecond line\nthird line\nItem \1 ends\n2 \$10\.00 \$20\.00$|^Subtotal [^]*\nAmount due \$.*$|^Pay soon\.$|^Pay \$[^]*\nReference A1$/gm;

async function renderItems(version: string, count: number, file: string): Promise<string[]> {
  const document = {
    ...base,
    template: `invoice/stripe/${version}`,
    items: makeItems(count),
    footer: 'Pay soon.',
    accountNumber: '000',
  };
  const pages = await renderPages(document, file);
  // The reference is on every page.
  expect(pages.filter((page) => !/^A1 · \$[\d,.]+ USD due/m.test(page))).toEqual([]);
  return joinPages(pages, blocks, 'Description');
}

function expectedBlocks(count: number): string[] {
  return [...Array.from({ length: count }, (_, index) => String(index + 1)), 'Subtotal', 'Pay', 'Pay'];
}

// The first two pages hold fewer than 20 of these items, so every block meets the end of a page.
const ranges = ['0001', '0002', '0003'].flatMap((version) =>
  [1, 6, 11, 16].map((firstCount) => ({ version, firstCount })),
);

for (const { version, firstCount } of ranges) {
  const counts = Array.from({ length: 5 }, (_, index) => firstCount + index);

  test(`invoices of ${String(firstCount)} to ${String(firstCount + 4)} items split no block in ${version}`, async ({}, testInfo) => {
    for (const count of counts) {
      const file = testInfo.outputPath(String(count));

      expect(await renderItems(version, count, file)).toEqual(expectedBlocks(count));
    }
  });
}

for (const version of ['0001', '0002', '0003']) {
  test(`an invoice of 100 items splits no block in ${version}`, async ({}, testInfo) => {
    expect(await renderItems(version, 100, testInfo.outputPath('100'))).toEqual(expectedBlocks(100));
  });
}

test('a long email address of the buyer stays on one line without a delivery address', async ({}, testInfo) => {
  const clientEmail = 'accounts.payable.department@northfield.example.com';
  const document = { ...base, template: 'invoice/stripe/0002', clientEmail };
  const [alone = ''] = await renderPages(document, testInfo.outputPath('alone'));
  const [beside = ''] = await renderPages(
    { ...document, shipTo: 'Northfield Warehouse' },
    testInfo.outputPath('beside'),
  );

  expect(alone).toContain(clientEmail);
  expect(beside).not.toContain(clientEmail);
});

test('the payment of a receipt stays together, and its note is on the last page', async ({}, testInfo) => {
  // Both meet the end of the second page.
  for (let count = 4; count < 9; count += 1) {
    const document = {
      ...base,
      template: 'invoice/stripe/0001',
      settings: { kind: 'receipt' },
      items: makeItems(count),
      paymentMethod: 'Visa - 0000',
      paidDate: '2027-03-12',
      closingNote: 'Goodbye.',
    };
    const pages = await renderPages(document, testInfo.outputPath(String(count)));

    expect(pages.filter((page) => /^Payment history$[^]*^Visa - 0000 March 12, 2027/m.test(page))).toHaveLength(1);
    expect(pages.at(-1)).toMatch(/^Goodbye\.$/m);
  }
});
