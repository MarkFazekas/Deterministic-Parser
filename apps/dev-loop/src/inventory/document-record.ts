import { hashBytes, type ImageFingerprint } from '../pdf/fingerprint.ts';
import { type EmbeddedFont, type PdfContent, readPdf } from '../pdf/open-pdf.ts';
import type { PageContent } from '../pdf/page-content.ts';
import { joinGlyphs } from '../pdf/text-lines.ts';

/** One text of a page with its left edge, baseline and type size. */
export interface RecordedText {
  readonly page: number;
  readonly x: number;
  readonly y: number;
  readonly size: number;
  readonly text: string;
}

/** What the dev loop remembers of a document, so that no file is read twice. */
export interface DocumentRecord {
  /** Path within the folder of the batch, with forward slashes. */
  readonly file: string;
  readonly hash: string;
  /** Why the document cannot become a template; missing when it can. */
  readonly setAside?: string;
  readonly pageCount: number;
  /** Width and height of the first page in points. */
  readonly paper: readonly number[];
  readonly metadata: Readonly<Record<string, string>>;
  readonly fonts: readonly EmbeddedFont[];
  readonly attachments: readonly string[];
  readonly links: readonly string[];
  readonly images: readonly ImageFingerprint[];
  readonly texts: readonly RecordedText[];
}

/** Fewer characters than this per page are the stamp of a scanner, not a document. */
const minimumCharacters = 40;
/** Later pages are not read. */
export const maximumPages = 100;

/** Why a scan is set aside. Its few characters, if any, say nothing about what it shows. */
const scan = 'no text, probably a scan';

/** Whether nobody can compare the texts of a document, because it is a scan, has only outlines or could not be read. */
export function hasNoText({ setAside, texts }: DocumentRecord): boolean {
  return texts.length === 0 || setAside === scan;
}

/** Reads a document. Never fails: a file that cannot be read is set aside with the reason. */
export async function readRecord(file: string, bytes: Uint8Array): Promise<DocumentRecord> {
  const empty = { file, hash: hashBytes(bytes), pageCount: 0, paper: [], metadata: {} } as const;
  const lists = { fonts: [], attachments: [], links: [], images: [], texts: [] };
  if (!isPdf(bytes)) {
    return { ...empty, ...lists, setAside: 'not a PDF', texts: readPlainText(file, bytes) };
  }
  try {
    return { ...empty, ...describe(await readPdf(bytes, maximumPages)) };
  } catch (error) {
    return { ...empty, ...lists, setAside: `cannot be read: ${String(error)}` };
  }
}

/** Some programs write a few bytes before the header. */
function isPdf(bytes: Uint8Array): boolean {
  return Buffer.from(bytes.subarray(0, 1024)).includes('%PDF-');
}

/** The words of a web page or an XML file, which the privacy check needs too. */
function readPlainText(file: string, bytes: Uint8Array): RecordedText[] {
  if (!/\.(?:html?|xml|txt|csv|json)$/i.test(file)) {
    return [];
  }
  const texts = Buffer.from(bytes)
    .toString('utf8')
    .split(/[<>\n]/);
  return texts.map((text) => ({ page: 1, x: 0, y: 0, size: 0, text: text.trim() })).filter(({ text }) => text !== '');
}

function describe(pdf: PdfContent): Omit<DocumentRecord, 'file' | 'hash'> {
  const texts = pdf.pages.flatMap((page, index) => recordTexts(page, index + 1));
  const characters = texts.reduce((sum, { text }) => sum + text.length, 0);
  return {
    ...(characters < minimumCharacters * pdf.pages.length && { setAside: scan }),
    pageCount: pdf.pageCount,
    paper: pdf.pages.slice(0, 1).flatMap(({ width, height }) => [round(width), round(height)]),
    metadata: pdf.metadata,
    fonts: pdf.fonts,
    attachments: pdf.attachments,
    links: pdf.links,
    images: pdf.pages.flatMap(({ images }) => images.flatMap(({ fingerprint }) => fingerprint ?? [])),
    texts,
  };
}

function recordTexts({ glyphs }: PageContent, page: number): RecordedText[] {
  return joinGlyphs(glyphs).map(({ x, y, size, text }) => ({
    page,
    x: round(x),
    y: round(y),
    size: round(size),
    text,
  }));
}

function round(points: number): number {
  return Math.round(points * 10) / 10;
}
