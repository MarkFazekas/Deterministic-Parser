import { expect, it } from 'vitest';

import { makeRecord } from '../testing/make-record.ts';
import type { AllowList } from './allow-list.ts';
import { checkValues, type FoundValues } from './check-values.ts';

const layout = [
  makeRecord('one.pdf', ['Total EUR 47.35', 'Paid 200.00', 'Fee 97.00', 'Quantity 1.00', 'Due 2 March 2026']),
];

async function check(text: string, before?: string, lists: AllowList[] = []): Promise<FoundValues> {
  const pushed = {
    file: 'a.ts',
    bytes: Buffer.from(text),
    ...(before !== undefined && { before: [Buffer.from(before)] }),
  };
  return checkValues([pushed], layout, lists);
}

it.each([
  ['an amount in a comment', '// such as 47.35', 'amount', '47.35'],
  ['an amount in another form', 'EUR 47,35', 'amount', '47.35'],
  ['a date in another form', "issueDate: '2026-03-02'", 'date', '2026-03-02'],
])('finds %s', async (_, text, kind, found) => {
  expect(await check(text)).toStrictEqual({ leaks: [{ file: 'a.ts', kind, found }], doubts: [] });
});

it('lists common amounts apart, and leaves out zero and the digits of code', async () => {
  const { leaks, doubts } = await check('"200", "97", 0, 1 and 47.36');

  expect(leaks).toStrictEqual([]);
  expect(doubts.map(({ found }) => found)).toStrictEqual(['200', '97']);
});

it('leaves out allowed values, binary files and lines that are public already', async () => {
  const lists = [{ file: 'apps/dev-loop/allowed.txt', lines: ['47.35 at 2026-03-02'] }];

  expect(await check('47.35, 2026-03-02', undefined, lists)).toStrictEqual({ leaks: [], doubts: [] });
  expect(await check('47.35\nnew', '47.35\nold')).toStrictEqual({ leaks: [], doubts: [] });
  expect(await check('\0 47.35')).toStrictEqual({ leaks: [], doubts: [] });
  expect(await check('now 47.35', 'was 47.35')).toMatchObject({ leaks: [{ found: '47.35' }] });
});
