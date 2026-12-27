import { expect, test } from '@playwright/test';

import { renderPages } from './page-breaks.ts';

const required = {
  template: 'transaction-statement/card-payment/0001',
  currency: 'USD',
  bankName: 'Example Bank',
  generatedDate: '2026-12-27',
  valueDate: '2026-12-05',
  amount: '19.99',
};
const footer = { contacts: [{ title: 'Visit a branch' }], legalText: 'First term.\nLast term.' };

/** Renders a statement and returns the lines of each page. */
async function render(fields: object, file: string): Promise<(readonly string[])[]> {
  const pages = await renderPages({ ...required, ...fields }, file);
  return pages.map((page) => page.split('\n'));
}

/** Takes the page number, which comes first, and the copyright line, which comes last, off each page. */
function takeEdges(pages: readonly (readonly string[])[]): { edges: (string | undefined)[][]; lines: string[] } {
  return {
    edges: pages.map((lines) => [lines[0], lines.at(-1)]),
    lines: pages.flatMap((lines) => lines.slice(1, -1)),
  };
}

function expectedEdges(pageCount: number): string[][] {
  return Array.from({ length: pageCount }, (_, index) => [
    `Page ${String(index + 1)} of ${String(pageCount)}`,
    '© 2026 Example Bank',
  ]);
}

test('a statement prints each text once, in reading order', async ({}, testInfo) => {
  const pages = await render({ accountHolder: 'Alex Sample', ...footer }, testInfo.outputPath('short'));

  expect(pages).toEqual([
    [
      'Page 1 of 1',
      'Example Bank USD Statement',
      'Generated on Dec 27, 2026',
      'Alex Sample',
      'Transaction',
      'Value date Description Money out',
      'Dec 5, 2026 19.99 USD',
      'Visit a branch First term.',
      'Last term.',
      '© 2026 Example Bank',
    ],
  ]);
});

test('the payment and the footer move to the next page as a whole', async ({}, testInfo) => {
  const payment = 'Transaction\nValue date Description Money out\nDec 5, 2026 19.99 USD\n';
  const footerLines = 'Visit a branch First term.\nLast term.\n©';
  const pagesOfBlocks = new Set<string>();
  // The footer and then the payment meet the end of the first page.
  for (let lineCount = 34; lineCount < 52; lineCount += 2) {
    const address = Array.from({ length: lineCount }, (_, index) => `Line ${String(index + 1)}`).join('\n');
    const pages = await render({ address, ...footer }, testInfo.outputPath(String(lineCount)));
    const texts = pages.map((lines) => lines.join('\n'));

    expect(takeEdges(pages).edges).toEqual(expectedEdges(pages.length));
    const [paymentPage, footerPage] = [payment, footerLines].map((block) =>
      texts.findIndex((text) => text.includes(block)),
    );
    pagesOfBlocks.add(`payment ${String(paymentPage)}, footer ${String(footerPage)}`);
  }

  expect([...pagesOfBlocks]).toEqual(['payment 0, footer 0', 'payment 0, footer 1', 'payment 1, footer 1']);
});

test('a legal text of several pages loses no line', async ({}, testInfo) => {
  const terms = Array.from({ length: 300 }, (_, index) => `Term ${String(index + 1)}.`);
  const pages = await render({ legalText: terms.join('\n') }, testInfo.outputPath('long'));
  const { edges, lines } = takeEdges(pages);

  expect(pages.length).toBeGreaterThan(2);
  expect(edges).toEqual(expectedEdges(pages.length));
  expect(lines.filter((line) => line.startsWith('Term'))).toEqual(terms);
});

test('the longest names stay on the last lines of the page', async ({}, testInfo) => {
  const copyrightHolder = `${'W'.repeat(49)} ${'W'.repeat(50)}`;
  const [lines = [], ...otherPages] = await render({ copyrightHolder }, testInfo.outputPath('names'));

  expect(otherPages).toEqual([]);
  expect(lines.join('').replaceAll(' ', '')).toContain(`©2026${copyrightHolder.replace(' ', '')}`);
});
