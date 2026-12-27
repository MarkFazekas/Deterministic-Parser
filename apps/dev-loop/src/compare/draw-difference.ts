// cspell:ignore SKRS -- a name of the canvas library

import { type Canvas, createCanvas, type SKRSContext2D } from '@napi-rs/canvas';

import type { Pixels } from '../pdf/fingerprint.ts';

/** Side of the squares, in pixels, whose average colours are compared. */
const squareSize = 8;
/** How far one colour channel of a square may be off, from 0 to 255. Text drawn with a similar font stays below. */
const maximumOffset = 40;

/** How much of a page looks different. */
export interface LookDifference {
  /** Squares that look different, as a share of all. */
  readonly share: number;
  /** The original, ours and the squares that differ, side by side, as a PNG. */
  readonly png: Uint8Array;
}

/** Compares two pages by the average colours of small squares, which finds missing fills, lines and pictures. */
export function drawDifference(original: Pixels, ours: Pixels): LookDifference {
  const [width, height] = [Math.max(original.width, ours.width), Math.max(original.height, ours.height)];
  const squares = listSquares(width, height);
  const different = squares.filter(([x, y]) => findOffset(original, ours, x, y) > maximumOffset);
  const canvas = createCanvas(width * 3, height);
  const context = canvas.getContext('2d');
  context.fillStyle = 'white';
  context.fillRect(0, 0, canvas.width, canvas.height);
  drawPixels(context, original, 0);
  drawPixels(context, ours, width);
  context.fillStyle = 'red';
  for (const [x, y] of different) {
    context.fillRect(width * 2 + x, y, squareSize, squareSize);
  }
  return { share: different.length / squares.length, png: toPng(canvas) };
}

function toPng(canvas: Canvas): Uint8Array {
  return canvas.toBuffer('image/png');
}

/** The top left corners of all squares. */
function listSquares(width: number, height: number): [x: number, y: number][] {
  const columns = Math.ceil(width / squareSize);
  return Array.from({ length: columns * Math.ceil(height / squareSize) }, (_, index) => [
    (index % columns) * squareSize,
    Math.floor(index / columns) * squareSize,
  ]);
}

function drawPixels(context: SKRSContext2D, { width, height, data }: Pixels, x: number): void {
  const image = context.createImageData(width, height);
  image.data.set(data);
  context.putImageData(image, x, 0);
}

/** The largest difference between the average colours of a square, over red, green and blue. */
function findOffset(original: Pixels, ours: Pixels, x: number, y: number): number {
  const offsets = [0, 1, 2].map((channel) =>
    Math.abs(findAverage(original, x, y, channel) - findAverage(ours, x, y, channel)),
  );
  return Math.max(...offsets);
}

/** The average of one colour channel in a square. Outside the page everything is white. */
function findAverage({ width, height, data }: Pixels, left: number, top: number, channel: number): number {
  let sum = 0;
  for (let index = 0; index < squareSize ** 2; index += 1) {
    const [x, y] = [left + (index % squareSize), top + Math.floor(index / squareSize)];
    const isInside = x < width && y < height;
    sum += (isInside ? data[(y * width + x) * 4 + channel] : undefined) ?? 255;
  }
  return sum / squareSize ** 2;
}
