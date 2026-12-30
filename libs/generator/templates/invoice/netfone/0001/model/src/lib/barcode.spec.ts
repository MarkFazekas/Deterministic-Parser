import { expect, it } from 'vitest';

import { drawBarcode } from './barcode';

/** The widths of the bars and gaps in turn, read back from the path. */
function readWidths(path: string): string {
  let end = 8;
  return Array.from(path.matchAll(/M(\d+) 0h(\d)/g), ([, start = '', width = '']) => {
    const gap = Number(start) - end;
    end = Number(start) + Number(width);
    return `${gap === 0 ? '' : String(gap)}${width}`;
  }).join('');
}

it('draws pairs of digits with the check value', () => {
  const { width, path } = drawBarcode('0014');

  // The start with 105, 00, 14, and (105 + 1 * 0 + 2 * 14) % 103 = 30.
  expect(readWidths(path)).toBe(`2112322122221222312121232331112`);
  expect(width).toBe(8 + 4 * 11 + 13 + 8);
});

it('draws the last of an odd number of digits by itself', () => {
  const { width, path } = drawBarcode('147');

  // The start with 105, 14, the change with 100, 23 for the 7, and (105 + 14 + 200 + 69) % 103 = 79.
  expect(readWidths(path)).toBe(`2112321222311141313121311341112331112`);
  expect(width).toBe(8 + 5 * 11 + 13 + 8);
});
