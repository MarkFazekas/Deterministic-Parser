import { expect, it } from 'vitest';

import { barcodeText, drawBarcode } from './barcode';

it('draws the character that starts and ends every barcode', () => {
  // One narrow bar, a wide gap, and so on: 12 units for each of the two, and a gap between them.
  const start = 'M0 0h1v1h-1zM3 0h1v1h-1zM5 0h2v1h-2zM8 0h2v1h-2zM11 0h1v1h-1z';
  const end = 'M13 0h1v1h-1zM16 0h1v1h-1zM18 0h2v1h-2zM21 0h2v1h-2zM24 0h1v1h-1z';

  expect(drawBarcode('')).toStrictEqual({ width: 25, path: start + end });
});

it('gives every character five bars and the same width, and no two the same bars', () => {
  const characters = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ-. $/+%'.match(/./g) ?? [];
  const barcodes = characters.map((character) => drawBarcode(character));

  expect(new Set(barcodes.map(({ path }) => path)).size).toBe(characters.length);
  expect(barcodes.filter(({ width }) => width !== 38)).toStrictEqual([]);
  expect(barcodes.filter(({ path }) => path.split('z').length !== 16)).toStrictEqual([]);
  expect(barcodeText.test(characters.join(''))).toBe(true);
});
