import { expect, it } from 'vitest';

import type { Pixels } from '../pdf/fingerprint.ts';
import { drawDifference } from './draw-difference.ts';

function paint(width: number, height: number, isBlack: (x: number) => boolean): Pixels {
  const data = Uint8ClampedArray.from({ length: width * height * 4 }, (_, index) =>
    index % 4 === 3 || !isBlack(Math.floor(index / 4) % width) ? 255 : 0,
  );
  return { width, height, data };
}

it('gives the share of the page that differs', () => {
  const white = paint(32, 32, () => false);

  expect(drawDifference(white, white).share).toBe(0);
  expect(
    drawDifference(
      white,
      paint(32, 32, (x) => x < 8),
    ).share,
  ).toBe(0.25);
  expect(
    drawDifference(
      white,
      paint(32, 32, (x) => x === 0),
    ).share,
  ).toBe(0);
});

it('takes what is outside the smaller page as white', () => {
  const { share, png } = drawDifference(
    paint(16, 16, () => true),
    paint(32, 16, () => true),
  );

  expect(share).toBe(0.5);
  // The PNG header holds the width: three pages of 32 pixels.
  expect(Buffer.from(png).readUInt32BE(16)).toBe(96);
});
