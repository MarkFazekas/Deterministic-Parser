import { expect, it } from 'vitest';

import { findTraces, type Traces } from './find-traces.ts';

function find(kind: keyof Traces, text: string): string[] {
  return [...findTraces([text])[kind]];
}

it.each([
  ['Total 12,345.67 EUR', ['1234567']],
  ['INV-90817/4', ['inv908174']],
  ['IBAN 1234 5678', ['12345678']],
  ['10,000.00 or 1234', []],
  ['2026-12-27, 27/12/2026, 20261227', []],
])('finds the codes in "%s"', (text, codes) => {
  expect(find('codes', text)).toStrictEqual(codes);
});

it.each([
  ['Write to Billing@Shop.example.com.', ['billing@shop.example.com']],
  ['see https://www.shop.example.com/a?b', ['shop.example.com']],
  ['input.ts and e.g. this', []],
])('finds the addresses in "%s"', (text, addresses) => {
  expect(find('addresses', text)).toStrictEqual(addresses);
});

it('finds each four words in a row that are long enough', () => {
  expect(find('phrases', 'Monthly fee: for garden work')).toStrictEqual([
    'monthly fee for garden',
    'fee for garden work',
  ]);
  expect(find('phrases', 'a b c d e')).toStrictEqual([]);
});

it('finds words with a capital, alone and in pairs, and apart from them the ordinary words', () => {
  expect(find('names', 'paid by Alex Sample Ltd')).toStrictEqual(['alex', 'sample', 'alex sample', 'sample ltd']);
  expect(find('words', 'paid by Alex')).toStrictEqual(['paid', 'by']);
});
