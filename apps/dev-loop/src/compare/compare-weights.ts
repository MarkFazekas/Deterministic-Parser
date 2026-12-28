import type { Pixels } from '../pdf/fingerprint.ts';
import type { Box } from '../pdf/matrix.ts';
import type { DrawnPage } from '../pdf/open-pdf.ts';
import type { PageContent } from '../pdf/page-content.ts';
import type { TextLine } from '../pdf/text-lines.ts';
import { pixelsPerPoint } from './compare-looks.ts';
import { boxOfText, describePlace, type Difference, pairTexts } from './compare-pdfs.ts';

/**
 * How many times the ink of one text may be that of the other. Bold digits have at least 1.3 times the ink; Arimo's
 * regular 1 has up to 1.26 times that of Arial. Bold words also have another width.
 */
const maximumInkRatio = 1.29;

/** A page as read and as drawn with `pixelsPerPoint`. */
export interface WholePage {
  readonly page: PageContent;
  readonly pixels: DrawnPage;
}

/**
 * Compares how bold the texts are by the ink on the page, because the name of a font often does not tell: some
 * programs give the regular and the bold font the same name.
 */
export function compareWeights(original: WholePage, ours: WholePage): Difference[] {
  const { pairs } = pairTexts(original.page, ours.page);
  return pairs
    .filter(([line]) => line.angle === 0)
    .map(([line, ourLine]) => ({ line, change: measureInk(ours.pixels, ourLine) / measureInk(original.pixels, line) }))
    .filter(({ change }) => Math.max(change, 1 / change) > maximumInkRatio)
    .map(({ line, change }) => ({
      kind: 'weight',
      message: `${String(Math.round(change * 100))}% of the ink: ${describePlace(line)}`,
    }));
}

/** The painted area of a text, measured in its type size, where a half painted pixel counts as half. */
function measureInk(pixels: Pixels, line: TextLine): number {
  const box = boxOfText(line);
  const levels = readLevels(pixels, box);
  // The paper takes more room than the letters.
  const paper = levels.toSorted((one, other) => one - other)[Math.floor(levels.length / 2)] ?? 0;
  const ink = levels.map((level) => Math.abs(level - paper)).reduce((sum, offset) => sum + offset, 0);
  const contrast = Math.abs(levelOf(line.color) - paper);
  return ink / contrast / (box.height * pixelsPerPoint) ** 2;
}

/** The brightness of a colour such as `#ff0000`, as the sum of its channels. */
function levelOf(color: string): number {
  const channels = [1, 3, 5].map((start) => Number.parseInt(color.slice(start, start + 2), 16));
  return channels.reduce((sum, channel) => sum + channel, 0);
}

/** The brightness of the pixels in a box and right around it. */
function readLevels({ width, data }: Pixels, { x, y, width: boxWidth, height }: Box): number[] {
  const left = Math.max(0, Math.floor(x * pixelsPerPoint) - 1);
  const top = Math.max(0, Math.floor(y * pixelsPerPoint) - 1);
  const right = Math.min(width, Math.ceil((x + boxWidth) * pixelsPerPoint) + 1);
  const bottom = Math.min(data.length / 4 / width, Math.ceil((y + height) * pixelsPerPoint) + 1);
  const columns = Math.max(0, right - left);
  return Array.from({ length: columns * Math.max(0, bottom - top) }, (_, index) => {
    const start = ((top + Math.floor(index / columns)) * width + left + (index % columns)) * 4;
    let level = 0;
    const channels = data.subarray(start, start + 3);
    for (const channel of channels) {
      level += channel;
    }
    return level;
  });
}
