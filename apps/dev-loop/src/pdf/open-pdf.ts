// cspell:ignore cmaps iccs -- folders of PDF.js

import path from 'node:path';

import { type Canvas, PngFilter } from '@napi-rs/canvas';
import {
  getDocument,
  OPS,
  type PDFDocumentProxy,
  type PDFPageProxy,
  VerbosityLevel,
} from 'pdfjs-dist/legacy/build/pdf.mjs';

import { hashBytes, type Pixels } from './fingerprint.ts';
import type { Matrix } from './matrix.ts';
import type { PageContent } from './page-content.ts';
import type { LoadedFont } from './page-reader.ts';
import { type Instructions, readInstructions } from './read-instructions.ts';

const pdfjsFolder = path.join(import.meta.dirname, '../../../../node_modules/pdfjs-dist');

/** Only for drawing: a font from here looks as if its file were in the PDF. */
const drawingOptions = { standardFontDataUrl: `${pdfjsFolder}/standard_fonts/` };

/** Writes a PNG about ten times as fast as usual, in a file twice as large. */
export const fastPng = { compressionLevel: 1, filters: PngFilter.None } as const;

/** A font in a PDF. */
export interface EmbeddedFont {
  /** Without the prefix of a subset, such as `AAAAAA+`. */
  readonly name: string;
  /** Hash of the font file, or empty when the file is not in the PDF. */
  readonly file: string;
}

/** Everything the dev loop reads from a PDF. */
export interface PdfContent {
  readonly pageCount: number;
  readonly pages: readonly PageContent[];
  readonly fonts: readonly EmbeddedFont[];
  /** Title, author, producer and the like, from both places where a PDF keeps them. */
  readonly metadata: Readonly<Record<string, string>>;
  /** Addresses that a click on the read pages opens. */
  readonly links: readonly string[];
  /** Names of attached files, such as the XML of an electronic invoice. */
  readonly attachments: readonly string[];
}

/** Reads a PDF up to the given page. Fails with an error that says why when the file is damaged or has a password. */
export async function readPdf(bytes: Uint8Array, lastPage = Infinity): Promise<PdfContent> {
  return withPdf(bytes, async (pdf) => {
    const pages: PageContent[] = [];
    const fonts = new Map<string, EmbeddedFont>();
    const links: string[] = [];
    for (let number = 1; number <= Math.min(pdf.numPages, lastPage); number += 1) {
      const page = await pdf.getPage(number);
      links.push(...(await readLinks(page)));
      pages.push(await readPage(page, fonts));
    }
    return { pageCount: pdf.numPages, pages, fonts: fonts.values().toArray(), links, ...(await readExtras(pdf)) };
  });
}

/** Draws a page. A CSS pixel, 0.75 points, is one pixel of the image at scale 1. */
export async function drawPages(bytes: Uint8Array, scale: number): Promise<DrawnPage[]> {
  return withPdf(
    bytes,
    async (pdf) => {
      const drawn: DrawnPage[] = [];
      for (let number = 1; number <= pdf.numPages; number += 1) {
        drawn.push(await drawPage(pdf, await pdf.getPage(number), scale));
      }
      return drawn;
    },
    drawingOptions,
  );
}

/** An image of a page. */
export interface DrawnPage extends Pixels {
  readonly png: Uint8Array;
  /** The same page with its lines, fills and pictures, but without text. */
  readonly shapes: Pixels;
}

async function withPdf<Outcome>(
  bytes: Uint8Array,
  read: (pdf: PDFDocumentProxy) => Promise<Outcome>,
  options: { standardFontDataUrl?: string } = {},
): Promise<Outcome> {
  const loading = getDocument({
    // A copy, because PDF.js takes the bytes away from its caller.
    data: new Uint8Array(bytes),
    fontExtraProperties: true,
    verbosity: VerbosityLevel.ERRORS,
    cMapUrl: `${pdfjsFolder}/cmaps/`,
    ...options,
    wasmUrl: `${pdfjsFolder}/wasm/`,
    iccUrl: `${pdfjsFolder}/iccs/`,
  });
  try {
    return await read(await loading.promise);
  } finally {
    await loading.destroy();
  }
}

async function readPage(page: PDFPageProxy, fonts: Map<string, EmbeddedFont>): Promise<PageContent> {
  const { width, height, transform } = page.getViewport({ scale: 1 });
  const list = await page.getOperatorList();
  await waitForObjects(page, list);
  const drawn = readInstructions(
    list,
    { width, height, matrix: transform as unknown as Matrix },
    {
      font: (id) => {
        const font = id === '' ? { name: '' } : (objectsWith(page, id).get(id) as PdfFont);
        const name = plainName(font.name);
        fonts.set(id, { name, file: font.data === undefined ? '' : hashBytes(font.data) });
        return { ...font, name, ...(font.fontMatrix && { fontMatrix: font.fontMatrix }) };
      },
      image: (id) => objectsWith(page, id).get(id) as Pixels | null,
    },
  );
  page.cleanup();
  return drawn;
}

async function readLinks(page: PDFPageProxy): Promise<string[]> {
  const annotations = (await page.getAnnotations()) as { url?: string; unsafeUrl?: string }[];
  // An address that a browser would not open is only in the second one.
  return annotations.flatMap(({ url, unsafeUrl }) => url ?? unsafeUrl ?? []);
}

/** Fonts and images arrive after the instructions that use them. */
async function waitForObjects(page: PDFPageProxy, { fnArray, argsArray }: Instructions): Promise<void> {
  const ids = argsArray.filter((_, index) => fnArray[index] === OPS.dependency).flat() as string[];
  const waitFor = async (id: string): Promise<unknown> =>
    new Promise((resolve) => {
      objectsWith(page, id).get(id, resolve);
    });
  await Promise.all(ids.map(async (id) => waitFor(id)));
}

/** Fonts, and images that several pages use, belong to the document. */
function objectsWith(page: PDFPageProxy, id: string): PDFPageProxy['objs'] {
  return id.startsWith('g_') ? page.commonObjs : page.objs;
}

interface PdfFont extends LoadedFont {
  readonly data?: Uint8Array;
}

function plainName(name: string): string {
  return name.replace(/^[A-Z]{6}\+/, '');
}

async function readExtras(pdf: PDFDocumentProxy): Promise<Pick<PdfContent, 'attachments' | 'metadata'>> {
  const { info: properties, metadata } = await pdf.getMetadata();
  const entries = [...Object.entries(properties), ...((metadata as Iterable<[string, unknown]> | null) ?? [])];
  const attachments = (await pdf.getAttachments()) as ReadonlyMap<string, { filename: string }> | null;
  return {
    metadata: Object.fromEntries(entries.filter((entry): entry is [string, string] => typeof entry[1] === 'string')),
    attachments: Array.from(attachments?.values() ?? [], ({ filename }) => filename),
  };
}

/** What PDF.js uses in Node to make canvases without a browser, which its types leave open. */
interface CanvasFactory {
  readonly create: (width: number, height: number) => { readonly canvas: Canvas };
}

async function drawPage(pdf: PDFDocumentProxy, page: PDFPageProxy, scale: number): Promise<DrawnPage> {
  const viewport = page.getViewport({ scale: (scale * 96) / 72 });
  const [width, height] = [Math.ceil(viewport.width), Math.ceil(viewport.height)];
  const draw = async (codes: ReadonlySet<number>): Promise<Canvas> => {
    const { canvas } = (pdf.canvasFactory as CanvasFactory).create(width, height);
    const operationsFilter = (index: number, { fnArray }: Instructions): boolean => !codes.has(fnArray[index] ?? 0);
    await page.render({ canvas: canvas as unknown as HTMLCanvasElement, viewport, operationsFilter }).promise;
    return canvas;
  };
  const readPixels = (canvas: Canvas): Pixels => canvas.getContext('2d').getImageData(0, 0, width, height);
  const whole = await draw(new Set());
  const shapes = await draw(new Set([OPS.showText]));
  const { data } = readPixels(whole);
  return { width, height, data, png: whole.toBuffer('image/png', fastPng), shapes: readPixels(shapes) };
}
