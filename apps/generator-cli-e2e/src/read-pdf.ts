import { readFileSync } from 'node:fs';

import { getDocument, type PDFDocumentProxy, type PDFPageProxy } from 'pdfjs-dist/legacy/build/pdf.mjs';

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
  return mapPages(file, summarize);
}

/** The content of a PDF file without the time when it was made, to compare two files. */
export function withoutDates(pdf: Buffer): string {
  return pdf.toString('latin1').replaceAll(/\/(?:CreationDate|ModDate) \(.*?\)/g, '');
}

/** Draws each page of a PDF as a PNG image, in which a CSS pixel is one pixel. */
export async function drawPdf(file: string): Promise<Buffer[]> {
  return mapPages(file, draw);
}

/** Finds where each text of a PDF ends, in points from the left edge of its page. */
export async function readTextEnds(file: string): Promise<Map<string, number>> {
  const pages = await mapPages(file, async (page) => {
    const { items } = await page.getTextContent();
    return items
      .filter((item) => 'str' in item)
      .map(({ str, transform, width }): [string, number] => {
        const left = (transform as [number, number, number, number, number, number])[4];
        return [str, left + width];
      });
  });
  return new Map(pages.flat());
}

/** A text of a page with its place in points, from the left and the bottom edge, and its type size. */
export interface PlacedText {
  readonly text: string;
  readonly left: number;
  readonly baseline: number;
  readonly size: number;
}

/** Finds the place and the type size of each text, page by page. */
export async function readPlacedTexts(file: string): Promise<PlacedText[][]> {
  return mapPages(file, async (page) => {
    const { items } = await page.getTextContent();
    return items
      .filter((item) => 'str' in item)
      .map(({ str, transform }) => {
        const matrix = transform as [number, number, number, number, number, number];
        return { text: str, left: matrix[4], baseline: matrix[5], size: matrix[0] };
      });
  });
}

async function mapPages<Outcome>(
  file: string,
  read: (page: PDFPageProxy, pdf: PDFDocumentProxy) => Promise<Outcome>,
): Promise<Outcome[]> {
  const loading = getDocument({ data: new Uint8Array(readFileSync(file)), fontExtraProperties: true });
  const pdf = await loading.promise;
  const pages = await Promise.all(Array.from({ length: pdf.numPages }, (_, index) => pdf.getPage(index + 1)));
  const outcomes = await Promise.all(pages.map((page) => read(page, pdf)));
  await loading.destroy();
  return outcomes;
}

/** The part of the canvas that PDF.js uses in Node which its types leave open. */
interface NodeCanvas extends HTMLCanvasElement {
  readonly toBuffer: (type: 'image/png') => Buffer;
}

async function draw(page: PDFPageProxy, pdf: PDFDocumentProxy): Promise<Buffer> {
  const viewport = page.getViewport({ scale: 96 / 72 });
  const { canvas } = (pdf.canvasFactory as CanvasFactory).create(viewport.width, viewport.height);
  await page.render({ canvas, viewport }).promise;
  return canvas.toBuffer('image/png');
}

/** Makes canvases without a browser. */
interface CanvasFactory {
  readonly create: (width: number, height: number) => { readonly canvas: NodeCanvas };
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
