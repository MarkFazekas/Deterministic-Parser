import Big from 'big.js';
import { expect, it } from 'vitest';

import { writeInWords } from './words';

it('starts with a capital letter and always has a fraction', () => {
  expect(writeInWords(new Big('12034'), 0)).toBe('Twelve thousand thirty-four 00/100');
});

it('writes the decimals of the currency as a fraction', () => {
  expect(writeInWords(new Big('63.5'), 2)).toBe('Sixty-three 50/100');
  expect(writeInWords(new Big('0.014'), 3)).toBe('Zero 014/1000');
});
