import { expect, test } from '@playwright/test';

import { renderPages } from './page-breaks.ts';
import { readPdf } from './read-pdf.ts';
import { findSamples } from './samples.ts';

const template = {
  template: 'invoice/postal-services/0001',
  currency: 'HUF',
  invoiceNumber: 'MR-63',
  sellerName: 'Moon Rental',
  footer: 'First footer line.\nLast footer line.',
};

function makeItems(count: number): object[] {
  return Array.from({ length: count }, (_, index) => ({
    description: `Item ${String(index + 1)} starts\nsecond line\nthird line`,
    unit: 'PC',
    unitPrice: '40',
    pricePer: '10',
  }));
}

/** An item up to the line of its price, which only an item on one page has. */
const wholeItem = /Item (\d+) starts(?:(?!Item \d+ starts)[^])*?HUF\/10 PC/g;

// The first page holds about 5 of these items and the others about 9, so every block meets the end of a page.
for (const firstCount of [1, 8]) {
  const counts = Array.from({ length: 7 }, (_, index) => firstCount + index);

  test(`invoices of ${String(firstCount)} to ${String(firstCount + 6)} items split no block`, async ({}, testInfo) => {
    for (const count of counts) {
      const offices = [{ name: 'Hill', days: [{ date: '2027-03-09', amount: '4' }] }];
      const pages = await renderPages(
        { ...template, items: makeItems(count), offices },
        testInfo.outputPath(String(count)),
      );

      expect(pages.flatMap((page) => Array.from(page.matchAll(wholeItem), ([, item]) => item))).toEqual(
        Array.from({ length: count }, (_, index) => String(index + 1)),
      );
      expect(pages.filter((page) => page.includes('TAXABLE') && page.includes('INVOICE GRAND TOTAL'))).toHaveLength(1);
      for (const [index, page] of pages.entries()) {
        expect(page).toContain('MR-63');
        expect(page).toContain(`Page ${String(index + 1)}/${String(pages.length)}`);
        expect(page).toContain('Last footer line.');
        expect(/Item \d+ starts/.test(page)).toBe(page.includes('Tariff no.'));
      }
      expect(pages.at(-1)).toContain('Informational data');
      expect(pages.at(-1)).not.toContain('INVOICE GRAND TOTAL');
    }
  });
}

test('the days of a post office continue on the next page below the header of their table', async ({}, testInfo) => {
  const days = Array.from({ length: 90 }, (_, index) => ({ amount: String(5001 + index) }));
  const pages = await renderPages({ ...template, offices: [{ name: 'Hill', days }] }, testInfo.outputPath('days'));
  const [, ...details] = pages;

  expect(details.length).toBeGreaterThan(1);
  expect(details.join('\n').match(/^(?:.* )?5\.0\d\d$/gm)).toHaveLength(90);
  for (const page of details) {
    expect(page).toContain("Day's value");
    expect(page).toContain('Last footer line.');
  }
});

for (const field of ['sellerAddress', 'buyerAddress', 'paymentNote', 'referenceNote']) {
  test(`${field} of several pages loses no line`, async ({}, testInfo) => {
    const lines = Array.from({ length: 160 }, (_, index) => `Line ${String(index + 1)}.`);
    // Without these, the address of the buyer would be printed three times.
    const others = { mailingAddress: 'Letter box', siteAddress: 'Workshop' };
    const pages = await renderPages({ ...template, ...others, [field]: lines.join('\n') }, testInfo.outputPath(field));

    expect(pages.length).toBeGreaterThan(2);
    expect(pages.join('\n').match(/Line \d+\./g)).toEqual(lines);
  });
}

const samples = findSamples().filter(({ name }) => name.startsWith('invoice/postal-services/0001/'));

for (const { name, pdf } of samples) {
  test(`${name} has the line of underscores below every table header`, async () => {
    const pages = await readPdf(pdf);

    for (const { lines } of pages) {
      const text = lines.join('\n');

      expect(text.match(/^_{91}$/gm)?.length ?? 0).toBe(text.includes('Tariff no.') ? 1 : 0);
    }
  });
}
