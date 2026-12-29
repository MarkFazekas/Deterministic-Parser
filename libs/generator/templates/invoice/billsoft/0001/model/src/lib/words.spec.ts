import Big from 'big.js';
import { expect, it } from 'vitest';

import { writeInWords } from './words';

it.each([
  ['0', 'Zero 00/100'],
  ['7', 'Seven 00/100'],
  ['13', 'Thirteen 00/100'],
  ['40', 'Forty 00/100'],
  ['85', 'Eighty-five 00/100'],
  ['100', 'One hundred 00/100'],
  ['519', 'Five hundred nineteen 00/100'],
  ['1000', 'One thousand 00/100'],
  ['12034', 'Twelve thousand thirty-four 00/100'],
  ['7000063', 'Seven million sixty-three 00/100'],
  ['1000000000000000000000', 'One sextillion 00/100'],
])('writes %s as "%s"', (amount, words) => {
  expect(writeInWords(new Big(amount), 0)).toBe(words);
});

it('writes the decimals of the currency as a fraction', () => {
  expect(writeInWords(new Big('63.5'), 2)).toBe('Sixty-three 50/100');
  expect(writeInWords(new Big('0.014'), 3)).toBe('Zero 014/1000');
});
