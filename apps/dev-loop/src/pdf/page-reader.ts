import { OPS } from 'pdfjs-dist/legacy/build/pdf.mjs';

import { fingerprintImage, type ImageFingerprint, type Pixels } from './fingerprint.ts';
import { GraphicsStack } from './graphics-state.ts';
import { type Box, type Matrix, multiply, transformBox } from './matrix.ts';
import type { Glyph, PlacedImage, Shape } from './page-content.ts';

/** The part of a font of PDF.js that the reader needs. */
export interface LoadedFont {
  readonly name: string;
  readonly fontMatrix?: readonly number[] | undefined;
}

/** Looks up what the instructions name only by an identifier. */
export interface PageObjects {
  readonly font: (id: string) => LoadedFont;
  readonly image: (id: string) => Pixels | null;
}

/** One character of a font. */
export interface FontGlyph {
  readonly unicode: string;
  readonly width: number;
  readonly isSpace: boolean;
}

/** How a path is painted, and two opposite corners of the box around it. An empty path has none. */
export type Path = readonly [painting: number, path: unknown, corners: Iterable<number> | null];

const invisible = 3;
const paintsBoth = [OPS.fillStroke, OPS.eoFillStroke, OPS.closeFillStroke, OPS.closeEOFillStroke];
const paintsFill: ReadonlySet<number> = new Set([OPS.fill, OPS.eoFill, ...paintsBoth]);
const paintsLine: ReadonlySet<number> = new Set([OPS.stroke, OPS.closeStroke, ...paintsBoth]);
/** One for each colour. Images of PDF.js with fewer have one bit per pixel. */
const smallestBytesPerPixel = 3;

/** Collects what the instructions of one page draw. */
export class PageReader {
  readonly glyphs: Glyph[] = [];
  readonly shapes: Shape[] = [];
  readonly images: PlacedImage[] = [];
  readonly stack: GraphicsStack;
  readonly objects: PageObjects;

  /** Starts with an empty page. */
  constructor(matrix: Matrix, objects: PageObjects) {
    this.stack = new GraphicsStack(matrix);
    this.objects = objects;
  }

  /** Draws characters; a number between them moves the next one to the left. */
  showText(items: readonly (FontGlyph | number)[]): void {
    const { state } = this.stack;
    const font = this.objects.font(state.fontId);
    const unit = (font.fontMatrix?.[0] ?? 0.001) * state.fontSize;
    for (const item of items) {
      if (typeof item === 'number') {
        this.stack.advance((-item * state.fontSize * state.horizontalScale) / 1000);
        continue;
      }
      const spacing = state.charSpacing + (item.isSpace ? state.wordSpacing : 0);
      const width = item.width * unit * state.horizontalScale;
      this.addGlyph(item.unicode, width, font.name);
      this.stack.advance(width + spacing * state.horizontalScale);
    }
  }

  /** Adds the box of a path that is painted, not one that only clips. */
  addPath([painting, , corners]: Path): void {
    if (corners === null) {
      return;
    }
    const { matrix, fill, stroke, lineWidth } = this.stack.state;
    const box = transformBox(matrix, corners);
    if (paintsFill.has(painting)) {
      this.shapes.push({ kind: 'fill', ...box, color: fill });
    }
    if (paintsLine.has(painting)) {
      this.shapes.push({ kind: 'line', ...thicken(box, lineWidth * scaleOf(matrix)), color: stroke });
    }
  }

  /** Adds an image, which a PDF always draws into the unit square. */
  addImage(image: Pixels | null): void {
    const box = transformBox(this.stack.state.matrix, [0, 0, 1, 1]);
    const fingerprint = image === null ? undefined : fingerprintOf(image);
    this.images.push(fingerprint === undefined ? box : { ...box, fingerprint });
  }

  private addGlyph(text: string, width: number, font: string): void {
    const { state, textMatrix } = this.stack;
    if (state.renderingMode === invisible) {
      return;
    }
    const matrix = multiply(multiply(state.matrix, textMatrix), [1, 0, 0, 1, 0, state.rise]);
    this.glyphs.push({
      text,
      x: matrix[4],
      y: matrix[5],
      width: width * scaleOf(matrix),
      size: Math.abs(state.fontSize) * Math.hypot(matrix[2], matrix[3]),
      angle: Math.round((Math.atan2(matrix[1], matrix[0]) * 180) / Math.PI),
      font,
      color: state.fill,
    });
  }
}

function scaleOf(matrix: Matrix): number {
  return Math.hypot(matrix[0], matrix[1]);
}

/** Gives a line, whose path has no width, the size that it has on paper. */
function thicken({ x, y, width, height }: Box, thickness: number): Box {
  const half = thickness / 2;
  return { x: x - half, y: y - half, width: width + thickness, height: height + thickness };
}

function fingerprintOf(image: Pixels): ImageFingerprint | undefined {
  const pixelCount = image.width * image.height;
  // PDF.js can also deliver a bitmap without bytes.
  const { length = 0 } = (image.data as Pixels['data'] | undefined) ?? {};
  return length < pixelCount * smallestBytesPerPixel ? undefined : fingerprintImage(image);
}
