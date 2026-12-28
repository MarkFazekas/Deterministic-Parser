import type { ImageFingerprint } from './fingerprint.ts';
import type { Box } from './matrix.ts';

/** One character as drawn. The origin is on the baseline. */
export interface Glyph {
  readonly text: string;
  readonly x: number;
  readonly y: number;
  readonly width: number;
  readonly size: number;
  /** Direction of the text in degrees, clockwise; 0 is normal. */
  readonly angle: number;
  readonly font: string;
  readonly color: string;
}

/** A filled or stroked path, as the box around it. */
export interface Shape extends Box {
  readonly kind: 'fill' | 'line';
  readonly color: string;
}

/** An image as placed on the page. */
export interface PlacedImage extends Box {
  /** Missing when PDF.js has no pixels, such as for an image it cannot decode. */
  readonly fingerprint?: ImageFingerprint;
}

/** Everything visible on a page, in the order of painting. */
export interface PageContent {
  readonly width: number;
  readonly height: number;
  readonly glyphs: readonly Glyph[];
  readonly shapes: readonly Shape[];
  readonly images: readonly PlacedImage[];
}
