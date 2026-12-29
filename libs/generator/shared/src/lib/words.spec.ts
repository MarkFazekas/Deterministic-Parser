import Big from 'big.js';
import { expect, it } from 'vitest';

import { writeWholeInWords } from '../model';

it.each([
  ['0', 'zero'],
  ['7', 'seven'],
  ['13', 'thirteen'],
  ['40', 'forty'],
  ['85', 'eighty-five'],
  ['100', 'one hundred'],
  ['519', 'five hundred nineteen'],
  ['1000', 'one thousand'],
  ['12034', 'twelve thousand thirty-four'],
  ['7000063', 'seven million sixty-three'],
  ['1000000000000000000000', 'one sextillion'],
  ['63.99', 'sixty-three'],
])('writes %s as "%s"', (amount, words) => {
  expect(writeWholeInWords(new Big(amount))).toBe(words);
});
