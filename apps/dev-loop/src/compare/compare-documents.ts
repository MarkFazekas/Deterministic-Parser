import { drawPages, type PdfContent, readPdf } from '../pdf/open-pdf.ts';
import { compareLooks, pixelsPerPoint } from './compare-looks.ts';
import { comparePdfs, type Difference } from './compare-pdfs.ts';
import { compareWeights, type WholePage } from './compare-weights.ts';

/** Every difference between two PDFs, and a picture for each page that both have. */
export interface Comparison {
  readonly differences: readonly Difference[];
  readonly pictures: readonly Uint8Array[];
}

/** Compares two PDFs by their texts, by the ink of the texts and by their look. */
export async function compareDocuments(original: Uint8Array, ours: Uint8Array): Promise<Comparison> {
  const [left, right] = [await readWhole(original), await readWhole(ours)];
  // A missing page is a difference of the page count.
  const looks = left.pages.flatMap((page, index) =>
    right.pages.slice(index, index + 1).map((ourPage) => comparePage(page, ourPage)),
  );
  return {
    differences: [
      ...comparePdfs(left.pdf, right.pdf),
      ...looks.flatMap(({ differences }, index) =>
        differences.map((difference) => ({ ...difference, page: index + 1 })),
      ),
    ],
    pictures: looks.map(({ png }) => png),
  };
}

async function readWhole(bytes: Uint8Array): Promise<{ pdf: PdfContent; pages: WholePage[] }> {
  const pdf = await readPdf(bytes);
  // The scale counts pixels of CSS, of which 96 make 72 points.
  const drawn = await drawPages(bytes, (pixelsPerPoint * 72) / 96);
  return {
    pdf,
    pages: drawn.flatMap((pixels, index) => pdf.pages.slice(index, index + 1).map((page) => ({ page, pixels }))),
  };
}

function comparePage(original: WholePage, ours: WholePage): { differences: Difference[]; png: Uint8Array } {
  const { places, png } = compareLooks(original.pixels, ours.pixels);
  const looks = places.map(({ x, y, width, height }): Difference => ({
    kind: 'look',
    message: `another colour at ${String(x)}, ${String(y)}, ${String(width)} wide and ${String(height)} high`,
  }));
  return { differences: [...compareWeights(original, ours), ...looks], png };
}
