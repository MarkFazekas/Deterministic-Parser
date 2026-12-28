import { expect, it } from 'vitest';

import { readTypedNumber } from './typed-number';

it.each([
  ['', ''],
  ['12.50', '12.50'],
  [' 12 ', '12'],
  ['12.', '12'],
  ['12,', '12'],
  ['.5', '0.5'],
  [',5', '0.5'],
  ['12,5', '12.5'],
  ['0,125', '0.125'],
  ['10,5555', '10.5555'],
])('reads %j as %j', (text, expected) => {
  expect(readTypedNumber(text)).toBe(expected);
});

it.each(['1,249', '1,249.50', '1.249,50', '-5', '1e3', 'ten', '.'])('leaves %j to be reported', (text) => {
  expect(readTypedNumber(text)).toBe(text);
});
