import { readFileSync } from 'node:fs';

import { getDocument, type PDFPageProxy } from 'pdfjs-dist/legacy/build/pdf.mjs';

/** What a reader or a parser gets from one page. */
export interface PageSummary {
  /** Width and height in points. */
  readonly size: readonly number[];
  readonly lines: readonly string[];
  /** Names of the fonts, each with a note if its file is not in the PDF. */
  readonly fonts: readonly string[];
}

/** Reads the pages of a PDF. */
export async function readPdf(file: string): Promise<PageSummary[]> {
  const loading = getDocument({ data: new Uint8Array(readFileSync(file)), fontExtraProperties: true });
  const pdf = await loading.promise;
  const pages = await Promise.all(Array.from({ length: pdf.numPages }, (_, index) => pdf.getPage(index + 1)));
  const summaries = await Promise.all(pages.map((page) => summarize(page)));
  await loading.destroy();
  return summaries;
}

async function summarize(page: PDFPageProxy): Promise<PageSummary> {
  // This loads the fonts.
  await page.getOperatorList();
  const { items } = await page.getTextContent();
  const texts = items.filter((item) => 'str' in item);
  const fontIds = new Set(texts.map(({ fontName }) => fontName));
  return {
    size: page.view.slice(2),
    lines: texts
      .map(({ str, hasEOL }) => (hasEOL ? `${str}\n` : str))
      .join('')
      .split('\n'),
    fonts: Array.from(fontIds, (id) => describeFont(page.commonObjs.get(id) as EmbeddedFont)).toSorted((left, right) =>
      left.localeCompare(right),
    ),
  };
}

/** The part of the font object of PDF.js that its types leave open. */
interface EmbeddedFont {
  readonly name: string;
  readonly missingFile: boolean;
}

function describeFont({ name, missingFile }: EmbeddedFont): string {
  // The prefix, such as `AAAAAA+`, only marks a font reduced to the characters in use.
  const plainName = name.replace(/^[A-Z]{6}\+/, '');
  return missingFile ? `${plainName} (not embedded)` : plainName;
}
