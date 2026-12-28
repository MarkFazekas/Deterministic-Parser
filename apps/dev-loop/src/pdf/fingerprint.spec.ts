import { expect, it } from 'vitest';

import { makePicture } from '../testing/make-pdf.ts';
import { fingerprintImage, isSameImage } from './fingerprint.ts';

const pixels = makePicture(90, 80);
const picture = fingerprintImage(pixels);

it('recognises an image in another size', () => {
  const larger = fingerprintImage(makePicture(180, 160));

  expect(larger.pixels).not.toBe(picture.pixels);
  expect(isSameImage(picture, larger)).toBe(true);
});

it('ignores that a PDF has no transparency', () => {
  const { width, height, data } = makePicture(9, 8);
  const withAlpha = Uint8Array.from({ length: width * height * 4 }, (_, index) =>
    index % 4 === 3 ? 255 : (data[Math.floor(index / 4) * 3 + (index % 4)] ?? 0),
  );

  const opaque = fingerprintImage({ width, height, data });

  expect(fingerprintImage({ width, height, data: withAlpha })).toStrictEqual(opaque);
});

it('tells different images apart', () => {
  const turned = fingerprintImage({ ...pixels, data: pixels.data.toReversed() });

  expect(isSameImage(picture, turned)).toBe(false);
});

it('compares plain images only by their pixels', () => {
  const [white, gray] = [255, 128].map((value) =>
    fingerprintImage({ width: 9, height: 8, data: new Uint8Array(216).fill(value) }),
  );

  expect(white?.look).toBe('');
  expect(isSameImage(white!, white!)).toBe(true);
  expect(isSameImage(white!, gray!)).toBe(false);
});
