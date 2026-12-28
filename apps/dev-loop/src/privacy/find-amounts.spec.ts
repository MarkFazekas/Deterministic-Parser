import { expect, it } from 'vitest';

import { findAmounts } from './find-amounts.ts';

it.each([
  ['Total: $97.50', ['97.5 money']],
  ['"unitCost": "97"', ['97']],
  ['1.234,56 EUR', ['1234.56 money']],
  ["CHF 1'234.50", ['1234.5 money']],
  ['12&nbsp;990 Ft', ['12 money', '12990 money', '990 money']],
  ['EUR -45', ['45 money']],
  ['USD12.34', ['12.34 money']],
  ['1,234', ['1.234 money', '1234 money']],
  ['12_990', ['12990']],
  ['0.00', ['0 money']],
  ['PDF 1.4', ['1.4']],
  ['samples/amount_47.35.json', ['47.35 money']],
  ['samples/amount-47.35.pdf', ['47.35 money']],
  ['paid47.35', ['47.35 money']],
  ['total_1357 = 1', ['1357', '1']],
])('reads the amounts of "%s"', (text, amounts) => {
  expect(findAmounts(text).map(({ value, isMoney }) => (isMoney ? `${value} money` : value))).toStrictEqual(amounts);
});

it.each(['width: 12.50px', '27.00%', 'v1.2.3', 'v1.25', '1.2.3', 'INV-0042', '#407089', 'wiseWeb0001'])(
  'reads no amount in "%s"',
  (text) => {
    expect(findAmounts(text)).toStrictEqual([]);
  },
);
