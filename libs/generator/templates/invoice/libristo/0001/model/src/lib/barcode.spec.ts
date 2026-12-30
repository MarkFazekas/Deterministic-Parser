import { expect, it } from 'vitest';

import { drawBarcode } from './barcode';

it('draws every character by itself, between the start, the check value and the end', () => {
  // By the table of Code 128: start B, 1, A, the check value (104 + 17 + 2 * 33) % 103 = 84, the end.
  const widths = ['211214', '123221', '111323', '124112', '2331112'].join('');
  const { width, path } = drawBarcode('1A');

  expect(width).toBe(77);
  expect(path).toMatch(/^M10 0h2v1h-2z/);
  // The bars without the gaps between them.
  expect(path.replaceAll(/M\d+ 0h(\d)v1h-\1z/g, '$1')).toBe(widths.replaceAll(/(.)./g, '$1'));
});
