import type { Box } from '../pdf/matrix.ts';
import type { PdfContent } from '../pdf/open-pdf.ts';
import type { PageContent } from '../pdf/page-content.ts';
import { joinGlyphs, type TextLine } from '../pdf/text-lines.ts';

/** How far our PDF may be from the original. Lengths are in points. */
export const limits = {
  paper: 1,
  /** Start of a text and its baseline. */
  position: 1.5,
  /** Type size. */
  size: 0.3,
  /** Width of a text, as a share of the original's. A free font with the same widths stays far below. */
  width: 0.02,
  /** Each of red, green and blue, from 0 to 255. */
  color: 8,
} as const;

/** One difference beyond the limits. */
export interface Difference {
  readonly kind:
    'colour' | 'line break' | 'look' | 'page count' | 'paper' | 'position' | 'size' | 'text' | 'weight' | 'width';
  /** Counted from 1; missing when it concerns the whole document. */
  readonly page?: number;
  readonly message: string;
}

/** Compares the texts of two PDFs with their places and styles. Fonts are compared by the width of the texts. */
export function comparePdfs(original: PdfContent, ours: PdfContent): Difference[] {
  const pageDifferences = original.pages.flatMap((page, index) => {
    const ourPage = ours.pages[index];
    const differences = ourPage === undefined ? [] : comparePages(page, ourPage);
    return differences.map((difference) => ({ ...difference, page: index + 1 }));
  });
  return original.pageCount === ours.pageCount
    ? pageDifferences
    : [
        { kind: 'page count', message: `${String(original.pageCount)} became ${String(ours.pageCount)}` },
        ...pageDifferences,
      ];
}

function comparePages(original: PageContent, ours: PageContent): Difference[] {
  const { pairs, missing, extra } = pairTexts(original, ours);
  return [
    ...comparePaper(original, ours),
    ...describeUnpaired(missing, extra),
    ...pairs.flatMap(([line, ourLine]) => compareLines(line, ourLine)),
  ];
}

function comparePaper(original: PageContent, ours: PageContent): Difference[] {
  const isSame =
    Math.abs(original.width - ours.width) <= limits.paper && Math.abs(original.height - ours.height) <= limits.paper;
  return isSame ? [] : [{ kind: 'paper', message: `${describePaper(original)} became ${describePaper(ours)}` }];
}

function describePaper({ width, height }: PageContent): string {
  return `${round(width)} x ${round(height)}`;
}

/** The texts of two pages. */
export interface PairedLines {
  readonly pairs: readonly (readonly [TextLine, TextLine])[];
  readonly missing: readonly TextLine[];
  readonly extra: readonly TextLine[];
}

/** Pairs the equal texts of two pages, each with the nearest one that is still free. */
export function pairTexts(original: PageContent, ours: PageContent): PairedLines {
  const lines = joinGlyphs(original.glyphs);
  const free = new Set(joinGlyphs(ours.glyphs));
  const missing: TextLine[] = [];
  const pairs: [TextLine, TextLine][] = [];
  for (const line of lines) {
    const [nearest] = [...free]
      .filter(({ text }) => text === line.text)
      .toSorted((left, right) => distance(line, left) - distance(line, right));
    if (nearest === undefined) {
      missing.push(line);
    } else {
      free.delete(nearest);
      pairs.push([line, nearest]);
    }
  }
  return { pairs, missing, extra: [...free] };
}

/** The same characters in the same order, but in other pieces, are a line break; everything else is a wrong text. */
function describeUnpaired(missing: readonly TextLine[], extra: readonly TextLine[]): Difference[] {
  if (joinInReadingOrder(missing) === joinInReadingOrder(extra)) {
    return [
      ...missing.map((line): Difference => ({
        kind: 'line break',
        message: `only in the original: ${describePlace(line)}`,
      })),
      ...extra.map((line): Difference => ({ kind: 'line break', message: `only in ours: ${describePlace(line)}` })),
    ];
  }
  const free = new Set(extra);
  const changed = missing.map((line): Difference => {
    const ours = [...free].find((other) => distance(line, other) <= limits.position || isSameEnd(line, other));
    if (ours === undefined) {
      return { kind: 'text', message: `only in the original: ${describePlace(line)}` };
    }
    free.delete(ours);
    return { kind: 'text', message: `${describePlace(line)} became "${ours.text}"` };
  });
  return [
    ...changed,
    ...Array.from(free, (line): Difference => ({ kind: 'text', message: `only in ours: ${describePlace(line)}` })),
  ];
}

/** Whether two texts end at the same place, as amounts in a column do. */
function isSameEnd(line: TextLine, ours: TextLine): boolean {
  return distance({ ...line, x: line.x + line.width }, { ...ours, x: ours.x + ours.width }) <= limits.position;
}

/** The characters from top to bottom and from left to right, whatever the order of painting. */
function joinInReadingOrder(lines: readonly TextLine[]): string {
  return lines
    .toSorted((left, right) => (Math.abs(left.y - right.y) < 1 ? left.x - right.x : left.y - right.y))
    .map(({ text }) => text.replaceAll(/\s/g, ''))
    .join('');
}

function compareLines(line: TextLine, ours: TextLine): Difference[] {
  const differences: Difference[] = [];
  const report = (kind: Difference['kind'], isDifferent: boolean, message: string): void => {
    if (isDifferent) {
      differences.push({ kind, message: `${message}: ${describePlace(line)}` });
    }
  };
  const changeTo = (from: number, to: number): string => `${round(from)} became ${round(to)}`;
  const move = `moved by ${round(ours.x - line.x)}, ${round(ours.y - line.y)}`;
  report('position', distance(line, ours) > limits.position, move);
  report('size', Math.abs(line.size - ours.size) > limits.size, changeTo(line.size, ours.size));
  const maximumWidthChange = Math.max(1, line.width * limits.width);
  report('width', Math.abs(line.width - ours.width) > maximumWidthChange, changeTo(line.width, ours.width));
  report('colour', !isSameColor(line.color, ours.color), `${line.color} became ${ours.color}`);
  return differences;
}

function distance(left: TextLine, right: TextLine): number {
  return Math.max(Math.abs(left.x - right.x), Math.abs(left.y - right.y));
}

function isSameColor(left: string, right: string): boolean {
  if (left === right) {
    return true;
  }
  // A pattern has no channels, and `NaN` is within no limit.
  const channels = [1, 3, 5].map((start) =>
    Math.abs(Number.parseInt(left.slice(start, start + 2), 16) - Number.parseInt(right.slice(start, start + 2), 16)),
  );
  return channels.every((offset) => offset <= limits.color);
}

/** The box of the letters of a text, with those below the baseline. */
export function boxOfText({ x, y, width, size }: TextLine): Box {
  return { x, y: y - size * 0.75, width, height: size };
}

/** A text with its place, for a message. */
export function describePlace({ x, y, text }: TextLine): string {
  return `"${text}" at ${round(x)}, ${round(y)}`;
}

function round(length: number): string {
  return String(Math.round(length * 10) / 10);
}
