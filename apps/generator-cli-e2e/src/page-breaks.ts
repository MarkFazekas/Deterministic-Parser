import { writeFileSync } from 'node:fs';

import { runCli } from './cli.ts';
import { readPdf } from './read-pdf.ts';

/** Items of four lines each, because Chromium keeps shorter ones together even without a rule. */
export function makeItems(count: number): object[] {
  return Array.from({ length: count }, (_, index) => ({
    description: `Item ${String(index + 1)} starts\nsecond line\nthird line\nItem ${String(index + 1)} ends`,
    unitCost: '10',
    quantity: '2',
  }));
}

/** Renders a document and returns the text of each page. */
export async function renderPages(document: object, file: string): Promise<string[]> {
  writeFileSync(`${file}.json`, JSON.stringify(document));
  runCli(['render', `${file}.json`, `${file}.pdf`]);
  const pages = await readPdf(`${file}.pdf`);
  return pages.map(({ lines }) => lines.join('\n'));
}

/**
 * Joins the blocks of all pages without the table headers, and names every page that starts in a wrong way.
 * @param pages - The text of each page.
 * @param blocks - Matches each complete block, so that a split one is missing. It captures the number of an item.
 * @param tableHeader - The first word of the table header.
 */
export function joinPages(pages: readonly string[], blocks: RegExp, tableHeader: string): string[] {
  return pages.flatMap((page) => {
    const [first = 'blank page', ...others] = Array.from(
      page.matchAll(blocks),
      ([block, item]) => item ?? block.split(/[ \n]/, 1)[0] ?? '',
    );
    const isItem = /^\d/;
    if (isItem.test(first)) {
      return ['no table header', first, ...others];
    }
    return first === tableHeader && isItem.test(others[0] ?? '') ? others : [first, ...others];
  });
}
