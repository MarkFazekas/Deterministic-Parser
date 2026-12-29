// cspell:ignore alexsample -- an invented name in an address

import { expect, it } from 'vitest';

import { findNearby, findTraces, type Traces } from './find-traces.ts';

function find(kind: keyof Traces, ...texts: string[]): string[] {
  return [...findTraces(texts)[kind]];
}

it.each([
  ['Write to Billing@Shop.example.com.', ['billing@shop.example.com', 'shop.example.com']],
  ['href="https://www.shop.example.com/a?b"', ['shop.example.com']],
  ['mailto:billing%40shop.example.com', ['billing@shop.example.com', 'shop.example.com']],
  ['version 1.2 and e.g', []],
])('finds the addresses in "%s"', (text, addresses) => {
  expect(find('addresses', text)).toStrictEqual(addresses);
});

it('finds the neighbouring words of an address', () => {
  expect(find('addressPairs', 'Billing@garden-shop.example')).toStrictEqual(['billing garden', 'garden shop']);
});

it('finds each four words in a row that are long enough, also across lines', () => {
  const phrases = ['monthly fee for garden', 'fee for garden work'];

  expect(find('phrases', 'Monthly fee: for garden work')).toStrictEqual(phrases);
  expect(find('phrases', 'Monthly fee', 'for garden', 'work')).toStrictEqual(phrases);
  expect(find('phrases', 'a b c d e')).toStrictEqual([]);
});

it('finds the phrases around a line that repeats, and those that start in earlier texts', () => {
  expect(find('phrases', 'garden work', 'monthly fee', 'blue bench', 'garden work')).toStrictEqual([
    'garden work monthly fee',
    'work monthly fee blue',
    'monthly fee blue bench',
    'fee blue bench garden',
    'blue bench garden work',
  ]);

  const { last } = findTraces(['Pay the monthly fee']);

  expect([...findTraces(['for garden'], last).phrases]).toStrictEqual([
    'the monthly fee for',
    'monthly fee for garden',
  ]);
});

it('finds words with a capital, alone, in pairs and written together', () => {
  expect(find('names', 'paid by Alex Sample')).toStrictEqual(['alex', 'sample', 'alexsample']);
  expect(find('pairs', 'paid by Alex Li, UK EU')).toStrictEqual(['alex li']);
});

it('finds words in any case, and those close to each other in both orders', () => {
  expect(find('mentions', 'getAlex by-line SAMPLE')).toStrictEqual(['alex', 'line', 'sample']);
  expect([...findNearby(['alex', 'li'])]).toStrictEqual(['alex li', 'li alex']);
});

it('takes no word of an address as an ordinary one', () => {
  expect(find('words', 'paid by Alex, alex@shop.example.com, files/alex')).toStrictEqual(['paid', 'by']);
});

it('ignores the names of months among themselves, but not in a name', () => {
  expect(find('names', 'Date April')).toStrictEqual([]);
  expect(find('pairs', 'Jan Feb, Date Oct, Jan Sample')).toStrictEqual(['jan sample']);
  expect(find('phrases', 'January February March April')).toStrictEqual([]);
});
