// cspell:ignore SKRS -- a name of the canvas library

import { createCanvas, type SKRSContext2D } from '@napi-rs/canvas';

import type { Pixels } from '../pdf/fingerprint.ts';
import type { Box } from '../pdf/matrix.ts';
import { type DrawnPage, fastPng } from '../pdf/open-pdf.ts';
import { limits } from './compare-pdfs.ts';

/** Pixels for each point of the paper. A line of half a point covers a whole pixel, wherever it lies. */
export const pixelsPerPoint = 4;
/** Side of the squares in points in which differing pixels are counted and joined to places. */
const squareSize = 6;
/** In pixels. Fewer in a square come from the smoothing of edges. */
const smallestDifference = 4;

/** What looks different on a page. */
export interface LookDifference {
  /** In points. */
  readonly places: readonly Box[];
  /** The original, ours and the pixels that differ, side by side, as a PNG. */
  readonly png: Uint8Array;
}

/**
 * Compares two pages without their texts by their pixels, which finds every missing, moved or recoloured line, fill and
 * picture. A pixel is the same when its colour lies between the colours that the other page has nearby.
 */
export function compareLooks(original: DrawnPage, ours: DrawnPage): LookDifference {
  const [width, height] = [Math.max(original.width, ours.width), Math.max(original.height, ours.height)];
  const [left, right] = [original, ours].map(({ shapes }) => extend(shapes, width, height)) as [Pixels, Pixels];
  const different = new Uint8Array(width * height);
  markOutside(left, right, different);
  markOutside(right, left, different);
  return { places: findPlaces(different, width), png: draw([original, ours], different, width) };
}

/** Puts a page on white paper of the given size. */
function extend(page: Pixels, width: number, height: number): Pixels {
  const canvas = createCanvas(width, height);
  const context = canvas.getContext('2d');
  context.fillStyle = 'white';
  context.fillRect(0, 0, width, height);
  putPixels(context, page, 0);
  return context.getImageData(0, 0, width, height);
}

function putPixels(context: SKRSContext2D, { width, height, data }: Pixels, x: number): void {
  const image = context.createImageData(width, height);
  image.data.set(data);
  context.putImageData(image, x, 0);
}

/** Marks the pixels of a page whose colour the other page does not have nearby. */
function markOutside(page: Pixels, other: Pixels, different: Uint8Array): void {
  for (let index = 0; index < page.data.length; index += 1) {
    const pixel = Math.floor(index / 4);
    const color = page.data[index] ?? 0;
    const isSame = Math.abs(color - (other.data[index] ?? 0)) <= limits.color;
    // Few pixels differ at the same place, so only they need the slow search, and one channel of a pixel is enough.
    if (!isSame && different[pixel] === 0 && !hasColorNearby(other, index, color)) {
      different[pixel] = 1;
    }
  }
}

/** Whether a colour value lies between those that a page has around a place, given as an index of its data. */
function hasColorNearby({ width, height, data }: Pixels, index: number, color: number): boolean {
  const radius = Math.round(limits.position * pixelsPerPoint);
  const pixel = Math.floor(index / 4);
  const [column, row] = [pixel % width, Math.floor(pixel / width)];
  let [lowest, highest] = [255, 0];
  for (let y = Math.max(0, row - radius); y <= Math.min(height - 1, row + radius); y += 1) {
    for (let x = Math.max(0, column - radius); x <= Math.min(width - 1, column + radius); x += 1) {
      const value = data[(y * width + x) * 4 + (index % 4)] ?? 0;
      lowest = Math.min(lowest, value);
      highest = Math.max(highest, value);
    }
  }
  return color >= lowest - limits.color && color <= highest + limits.color;
}

/** Counts the marked pixels in squares and joins neighbouring squares of a row or a column. */
function findPlaces(different: Uint8Array, width: number): Box[] {
  const side = squareSize * pixelsPerPoint;
  const counts = new Map<string, number>();
  for (let index = different.indexOf(1); index !== -1; index = different.indexOf(1, index + 1)) {
    const square = `${String(Math.floor((index % width) / side))} ${String(Math.floor(index / width / side))}`;
    counts.set(square, (counts.get(square) ?? 0) + 1);
  }
  const squares = [...counts].filter(([, count]) => count >= smallestDifference).map(([square]) => square.split(' '));
  return joinBoxes(
    squares.map(([column, row]) => ({
      x: Number(column) * squareSize,
      y: Number(row) * squareSize,
      width: squareSize,
      height: squareSize,
    })),
  );
}

function joinBoxes(boxes: readonly Box[]): Box[] {
  let joined: Box[] = [];
  for (const box of boxes) {
    let whole = box;
    // A grown box can touch more.
    for (let near = joined.filter((other) => touches(whole, other)); near.length > 0;) {
      const parts = new Set(near);
      joined = joined.filter((other) => !parts.has(other));
      whole = surround([whole, ...near]);
      near = joined.filter((other) => touches(whole, other));
    }
    joined.push(whole);
  }
  return joined;
}

function touches(left: Box, right: Box): boolean {
  return (
    left.x <= right.x + right.width &&
    right.x <= left.x + left.width &&
    left.y <= right.y + right.height &&
    right.y <= left.y + left.height
  );
}

function surround(boxes: readonly Box[]): Box {
  const [x, y] = [Math.min(...boxes.map((box) => box.x)), Math.min(...boxes.map((box) => box.y))];
  return {
    x,
    y,
    width: Math.max(...boxes.map((box) => box.x + box.width)) - x,
    height: Math.max(...boxes.map((box) => box.y + box.height)) - y,
  };
}

function draw(pages: readonly Pixels[], different: Uint8Array, width: number): Uint8Array {
  const height = different.length / width;
  const canvas = createCanvas(width * 3, height);
  const context = canvas.getContext('2d');
  for (const [index, page] of pages.entries()) {
    putPixels(context, page, index * width);
  }
  const marks = new Uint8ClampedArray(different.length * 4).fill(255);
  for (let pixel = different.indexOf(1); pixel !== -1; pixel = different.indexOf(1, pixel + 1)) {
    // Red, because green and blue go.
    marks.fill(0, pixel * 4 + 1, pixel * 4 + 3);
  }
  putPixels(context, { width, height, data: marks }, width * 2);
  return canvas.toBuffer('image/png', fastPng);
}
