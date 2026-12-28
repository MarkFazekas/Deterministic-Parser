import { expect, it } from 'vitest';

import { findCodes } from './find-codes.ts';

function find(text: string): string[] {
  const codes = new Set<string>();
  findCodes(text, codes);
  return [...codes];
}

it.each([
  '7654321',
  '<td>7654321</td>',
  "format('7654321')",
  'https://example.com/7654321/?q=7654321&x=1',
  'invoice_7654321.pdf',
  '7,654,321.00',
  "2 7'654'321 3",
  '7 654 321,00 EUR',
  '007654321',
])('finds the number in %s', (text) => {
  expect(find(text)).toContain('7654321');
});

it('takes an amount for no month', () => {
  expect(find('2012.07')).toStrictEqual(['201207']);
  expect(find('2,012.07')).toStrictEqual(['201207']);
});

it.each(['1234-5678-9012', 'IBAN XX12 1234 5678 9012'])('finds the groups in %s', (text) => {
  expect(find(text)).toContain('123456789012');
});

it.each(['AB12-3456C', '<b>ab12/3456c</b>', 'files/AB12-3456C.pdf', "x='AB123456C'"])(
  'finds the code in %s',
  (text) => {
    expect(find(text)).toContain('ab123456c');
  },
);

it.each(['2026-12-27', '27/12/2026', '20261227', '202612', '12, 34, 56, 78, 90', '1.2.3.4.5', 'a1'.repeat(20)])(
  'finds nothing in %s',
  (text) => {
    expect(find(text)).toStrictEqual([]);
  },
);
