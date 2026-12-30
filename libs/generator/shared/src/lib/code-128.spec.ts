import { expect, it } from 'vitest';

import { drawCode128 } from './code-128';

it('draws the bars of the values and the end, between the empty spaces', () => {
  // The value 0 has the widths 212222, and the end has 2331112.
  const bars = 'M10 0h2v1h-2zM13 0h2v1h-2zM17 0h2v1h-2zM21 0h2v1h-2zM26 0h3v1h-3zM30 0h1v1h-1zM32 0h2v1h-2z';

  expect(drawCode128([0], 10)).toStrictEqual({ width: 44, path: bars });
});

it('gives every value three bars and the same width, and no two the same bars', () => {
  const barcodes = Array.from({ length: 106 }, (_, value) => drawCode128([value], 0));

  expect(new Set(barcodes.map(({ path }) => path)).size).toBe(106);
  expect(barcodes.filter(({ width }) => width !== 24)).toStrictEqual([]);
  expect(barcodes.filter(({ path }) => path.split('z').length !== 8)).toStrictEqual([]);
});
