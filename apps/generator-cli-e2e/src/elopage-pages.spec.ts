// cspell:ignore Seite hier klicken -- the German footer

import { expect, test } from '@playwright/test';

import { renderPages } from './page-breaks.ts';

const template = { template: 'invoice/elopage/0001', currency: 'EUR' };
/** Everything of an item, from its first line to its discount. */
const wholeItem = /Item (\d+) starts [^]*?Item \1 ends[^]*?Kind \1[^]*?Discount \(CODE\1\)/g;
const totals = /^Total [^]*?\nVat total /m;

/** Renders an invoice and returns the complete blocks of each page; a split one is missing. */
async function renderBlocks(count: number, file: string): Promise<string[][]> {
  const items = Array.from({ length: count }, (_, index) => {
    const id = String(index + 1);
    return {
      description: `Item ${id} starts here\nsecond line\nItem ${id} ends`,
      unitCost: '10',
      quantity: '1',
      productType: `Kind ${id}`,
      discount: '1',
      discountCode: `CODE${id}`,
    };
  });
  const document = {
    ...template,
    items,
    reverseChargeCountry: 'Testland',
    reverseChargeRate: '20',
    reverseChargeNote: 'Own note',
  };
  const pages = await renderPages(document, file);
  expect(pages.filter((page) => !page.includes('We ask you to pay this invoice'))).toEqual([]);
  expect(pages.map((_, index) => `Page ${String(index + 1)} / ${String(pages.length)}`)).toEqual(
    pages.map((page) => /Page \d+ \/ \d+/.exec(page)?.[0]),
  );
  return pages.map((page) => [
    ...Array.from(page.matchAll(wholeItem), ([, item = '']) => item),
    ...(totals.test(page) ? ['totals'] : []),
    ...(page.includes('* Own note') ? ['note'] : []),
  ]);
}

test('invoices of 1 to 24 items split no item and no totals, with the footer on every page', async ({}, testInfo) => {
  // The first page holds fewer than 12 of these items, so each block meets the end of a page.
  for (let count = 1; count <= 24; count += 1) {
    const pages = await renderBlocks(count, testInfo.outputPath(String(count)));

    expect(pages.flat()).toEqual([...Array.from({ length: count }, (_, index) => String(index + 1)), 'totals', 'note']);
  }
});

test('the header of the table is repeated, and the payment starts a new page', async ({}, testInfo) => {
  const items = Array.from({ length: 60 }, () => ({ description: 'Course' }));
  const pages = await renderPages({ ...template, items, paymentMethod: 'PayPal' }, testInfo.outputPath('payment'));

  expect(pages.length).toBeGreaterThan(2);
  expect(pages.map((page) => page.includes('Pos Description'))).toEqual(
    pages.map((_, index) => index < pages.length - 1),
  );
  expect(pages.at(-1)).toContain('Payment details');
  expect(pages.at(-1)).not.toContain('Vat total');
});

test('the footer is in the language of the labels, or missing with its page number', async ({}, testInfo) => {
  const german = await renderPages({ ...template, settings: { language: 'de' } }, testInfo.outputPath('german'));
  const without = await renderPages({ ...template, settings: { footer: false } }, testInfo.outputPath('without'));

  expect(german.join('\n')).toContain('Seite 1 / 1');
  expect(german.join('\n')).toContain('hier klicken');
  expect(without.join('\n')).not.toMatch(/Page|Click here/);
});
