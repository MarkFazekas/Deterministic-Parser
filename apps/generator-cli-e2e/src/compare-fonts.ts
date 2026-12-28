import { type PageSummary, readPdf } from './read-pdf.ts';

/** What a PDF with the original font shares with the one that has the bundled font. */
export interface FontComparison {
  /** Whether both have the same lines on the same pages of the same size. */
  readonly hasSameText: boolean;
  /** The fonts of the original PDF. */
  readonly fonts: readonly string[];
  /** The fonts that it should have: Arial for Arimo, and every other one unchanged. */
  readonly expectedFonts: readonly string[];
}

/** Compares the PDF with the original font with the committed one of the same input. */
export async function compareFonts(originalPdf: string, pdf: string): Promise<FontComparison> {
  const [original, bundled] = await Promise.all([readPdf(originalPdf), readPdf(pdf)]);
  return {
    hasSameText: JSON.stringify(withoutFonts(original)) === JSON.stringify(withoutFonts(bundled)),
    fonts: listFonts(original),
    expectedFonts: listFonts(bundled).map((font) => arialNames[font] ?? font),
  };
}

const arialNames: Readonly<Record<string, string>> = { 'Arimo-Bold': 'Arial-BoldMT', 'Arimo-Regular': 'ArialMT' };

function withoutFonts(pages: readonly PageSummary[]): Omit<PageSummary, 'fonts'>[] {
  return pages.map(({ size, lines }) => ({ size, lines }));
}

function listFonts(pages: readonly PageSummary[]): string[] {
  return [...new Set(pages.flatMap(({ fonts }) => fonts))].toSorted((left, right) => left.localeCompare(right));
}
