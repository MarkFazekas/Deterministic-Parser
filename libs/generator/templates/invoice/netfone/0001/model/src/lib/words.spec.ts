import Big from 'big.js';
import { expect, it } from 'vitest';

import { writeInWords } from './words';

it.each([
  ['0', 'zero'],
  ['12', 'twelve'],
  ['40', 'forty'],
  ['86', 'eighty-six'],
  ['300', 'three hundred'],
  ['715', 'seven hundred fifteen'],
  ['-15034', 'minus fifteen thousand thirty-four'],
  ['9000063', 'nine million sixty-three'],
])('writes %s as "%s"', (amount, words) => {
  expect(writeInWords(new Big(amount), 0)).toBe(words);
});

it('writes the decimals of the currency as a fraction', () => {
  expect(writeInWords(new Big('63.5'), 2)).toBe('sixty-three and 50/100');
  expect(writeInWords(new Big('-0.014'), 3)).toBe('minus zero and 014/1000');
});
