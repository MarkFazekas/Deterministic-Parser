import type { Glyph } from './page-content.ts';

/** Characters of one line in one style without a wide gap, such as one cell of a table row. */
export interface TextLine {
  readonly text: string;
  readonly x: number;
  /** The baseline. */
  readonly y: number;
  readonly width: number;
  readonly size: number;
  readonly angle: number;
  readonly font: string;
  readonly color: string;
}

/** A gap wider than this share of the type size is a space, even when the PDF has no character for it. */
const spaceWidth = 0.15;
/** A gap wider than this ends the text. */
const gapWidth = 0.9;

/** Joins characters into texts, in the order of painting. Spaces at the ends are dropped. */
export function joinGlyphs(glyphs: readonly Glyph[]): TextLine[] {
  const lines: TextLine[] = [];
  let hasSpace = false;
  for (const glyph of glyphs) {
    if (glyph.text.trim() === '') {
      hasSpace = true;
      continue;
    }
    const last = lines.at(-1);
    const gap = last === undefined ? undefined : gapBetween(last, glyph);
    if (last === undefined || gap === undefined) {
      lines.push({ ...glyph });
    } else {
      const space = hasSpace || gap > spaceWidth * glyph.size ? ' ' : '';
      const width = along(glyph, last) + glyph.width;
      lines[lines.length - 1] = { ...last, text: last.text + space + glyph.text, width };
    }
    hasSpace = false;
  }
  return lines;
}

/** The gap before a character that continues a text, and nothing when it starts another one. */
function gapBetween(line: TextLine, glyph: Glyph): number | undefined {
  const isSameStyle =
    line.font === glyph.font &&
    line.color === glyph.color &&
    line.angle === glyph.angle &&
    Math.abs(line.size - glyph.size) < 0.05;
  const gap = along(glyph, line) - line.width;
  const isNext = Math.abs(across(glyph, line)) < 0.1 * glyph.size && Math.abs(gap) < gapWidth * glyph.size;
  return isSameStyle && isNext ? gap : undefined;
}

/** Distance from the start of a text in its reading direction. */
function along(glyph: Glyph, line: TextLine): number {
  const angle = (line.angle * Math.PI) / 180;
  return (glyph.x - line.x) * Math.cos(angle) + (glyph.y - line.y) * Math.sin(angle);
}

function across(glyph: Glyph, line: TextLine): number {
  const angle = (line.angle * Math.PI) / 180;
  return (glyph.y - line.y) * Math.cos(angle) - (glyph.x - line.x) * Math.sin(angle);
}
