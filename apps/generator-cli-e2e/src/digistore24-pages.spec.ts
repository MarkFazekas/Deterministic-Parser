import { expect, test } from '@playwright/test';

import { joinPages, makeItems, renderPages } from './page-breaks.ts';

const template = { template: 'invoice/digistore24/0001', currency: 'USD' };
const seller = {
  sellerName: 'Example Seller',
  sellerEmail: 'help@example.com',
  sellerTaxIds: 'VAT ID 000',
  sellerWebsite: 'www.example.com',
};
const footer = 'Example Seller | help@example.com\nVAT ID 000\nwww.example.com';

/** Renders a document and takes the page number, which comes first, and the footer, which comes last, off each page. */
async function renderInner(fields: object, file: string): Promise<string[]> {
  const pages = await renderPages({ ...template, ...seller, ...fields }, file);
  return pages.map((page, index) => {
    const start = `Page ${String(index + 1)}/${String(pages.length)}\n`;
    expect(page.startsWith(start), page).toBe(true);
    expect(page.endsWith(`\n${footer}`), page).toBe(true);
    return page.slice(start.length, -footer.length);
  });
}

const blocks =
  /^Product Unit price Quantity Total price$|^Item (\d+) starts\nsecond line\nthird line\nItem \1 ends\nUSD 10\.00 2 USD 20\.00$|^Discount USD -1\.00$|^Net sum: .*\nVAT \(0%\): .*\nTotal sum: .*$/gm;

function expectedBlocks(count: number): string[] {
  return [...Array.from({ length: count }, (_, index) => String(index + 1)), 'Discount', 'Net'];
}

// The first two pages hold fewer than 28 of these items, so every block meets the end of a page.
for (const firstCount of [1, 8, 15, 22]) {
  const counts = Array.from({ length: 7 }, (_, index) => firstCount + index);

  test(`invoices of ${String(firstCount)} to ${String(firstCount + 6)} items split no block`, async ({}, testInfo) => {
    for (const count of counts) {
      const pages = await renderInner({ items: makeItems(count), discount: '1' }, testInfo.outputPath(String(count)));

      // The header also repeats above a discount that is alone on the last page.
      const found = joinPages(pages, blocks, 'Product').filter((block) => block !== 'Product');
      expect(found).toEqual(expectedBlocks(count));
    }
  });
}

test('notes of several pages lose no line and leave the footer free', async ({}, testInfo) => {
  const notes = Array.from({ length: 200 }, (_, index) => `Note ${String(index + 1)}.`);
  const pages = await renderInner({ notes: notes.join('\n') }, testInfo.outputPath('notes'));

  expect(pages.length).toBeGreaterThan(2);
  expect(pages.flatMap((page) => page.split('\n')).filter((line) => line.startsWith('Note'))).toEqual(notes);
});

test('the longest texts of the seller stay above the page number', async ({}, testInfo) => {
  const longest = {
    sellerName: 'M'.repeat(80),
    sellerAddress: 'M'.repeat(180),
    sellerEmail: 'M'.repeat(80),
    sellerTaxIds: 'M'.repeat(180),
    sellerWebsite: `${'M'.repeat(78)}ZZ`,
  };
  const pages = await renderPages({ ...template, ...longest }, testInfo.outputPath('seller'));

  expect(pages).toHaveLength(1);
  expect(pages[0]).toMatch(/\nM{78}ZZ$/);
});
