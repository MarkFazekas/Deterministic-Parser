import { readFileSync, writeFileSync } from 'node:fs';

import { expect, test } from '@playwright/test';

import { runCli } from './cli.ts';
import { readPdf } from './read-pdf.ts';
import { findSamples } from './samples.ts';

const samples = findSamples().filter(({ name }) => name.startsWith('invoice/wise-web/0001/'));

/**
 * Renders an invoice and returns the text of each page. Its items have four lines each, because Chromium keeps shorter
 * ones together even without a rule.
 */
async function renderItems(count: number, file: string, terms = 'Pay soon.'): Promise<string[]> {
  const items = Array.from({ length: count }, (_, index) => ({
    description: `Item ${String(index + 1)} starts\nsecond line\nthird line\nItem ${String(index + 1)} ends`,
    unitCost: '10',
    quantity: '2',
  }));
  const texts = { terms, bankDetails: 'Account 000' };
  writeFileSync(
    `${file}.json`,
    JSON.stringify({ template: 'invoice/wise-web/0001', currency: 'USD', items, ...texts }),
  );
  runCli(['render', `${file}.json`, `${file}.pdf`]);
  const pages = await readPdf(`${file}.pdf`);
  return pages.map(({ lines }) => lines.join('\n'));
}

/** Reduces the text of a page to its blocks in reading order; a split or incomplete block is missing from it. */
function findBlocks(page: string): string[] {
  const blocks =
    /^Description Unit cost QTY Amount$|^Item (\d+) starts\nsecond line\nthird line\nItem \1 ends\n10 2 20$|^TERMS\nPay soon\.$|^SUBTOTAL [^]*\nINVOICE TOTAL\nUS\$ .*$|^BANK ACCOUNT DETAILS\nAccount 000$/gm;
  return Array.from(page.matchAll(blocks), ([block, item]) => item ?? block.split(/[ \n]/, 1)[0] ?? '');
}

/** Joins the blocks of all pages without the table headers, and names every page that starts in a wrong way. */
function joinPages(pages: readonly string[]): string[] {
  return pages.flatMap((page) => {
    const [first = 'blank page', ...others] = findBlocks(page);
    const isItem = /^\d/;
    if (isItem.test(first)) {
      return ['no table header', first, ...others];
    }
    return first === 'Description' && isItem.test(others[0] ?? '') ? others : [first, ...others];
  });
}

function expectedBlocks(count: number): string[] {
  return [...Array.from({ length: count }, (_, index) => String(index + 1)), 'TERMS', 'SUBTOTAL', 'BANK'];
}

// The first two pages hold fewer than 50 of these items, so every block meets the end of a page.
for (const firstCount of [1, 11, 21, 31, 41]) {
  const counts = Array.from({ length: 10 }, (_, index) => firstCount + index);

  test(`invoices of ${String(firstCount)} to ${String(firstCount + 9)} items split no block`, async ({}, testInfo) => {
    for (const count of counts) {
      const pages = await renderItems(count, testInfo.outputPath(String(count)));

      expect(joinPages(pages)).toEqual(expectedBlocks(count));
    }
  });
}

test('the bank details follow long terms without losing their heading', async ({}, testInfo) => {
  // The bank details meet the end of the first page.
  for (let lineCount = 28; lineCount < 38; lineCount += 1) {
    const terms = 'Pay soon.\n'.repeat(lineCount);
    const pages = await renderItems(1, testInfo.outputPath(String(lineCount)), terms);

    expect(joinPages(pages)).toEqual(expectedBlocks(1));
  }
});

test('an invoice of 200 items splits no block', async ({}, testInfo) => {
  const pages = await renderItems(200, testInfo.outputPath('200'));

  expect(joinPages(pages)).toEqual(expectedBlocks(200));
});

const textFields = ['invoiceNumber', 'purchaseOrder', 'companyDetails', 'billTo', 'terms', 'bankDetails'] as const;

for (const { name, input, pdf } of samples) {
  test(`${name} prints its texts completely`, async () => {
    type InvoiceTexts = Partial<Record<(typeof textFields)[number], string>> & {
      readonly items?: readonly { readonly description: string }[];
    };
    const invoice = JSON.parse(readFileSync(input, 'utf8')) as InvoiceTexts;
    const texts = [
      ...textFields.map((field) => invoice[field] ?? ''),
      ...(invoice.items ?? []).map(({ description }) => description),
    ];
    const lines = texts.flatMap((text) => text.replaceAll(/[^\S\n]/g, '').split('\n'));

    const pages = await readPdf(pdf);
    // A long word is broken into lines without a hyphen.
    const printed = pages
      .flatMap((page) => page.lines)
      .join('')
      .replaceAll(/\s/g, '');

    expect(lines.filter((line) => !printed.includes(line))).toEqual([]);
  });
}
