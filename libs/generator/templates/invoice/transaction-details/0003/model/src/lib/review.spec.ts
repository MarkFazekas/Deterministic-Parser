import { expect, it } from 'vitest';

import { reviewTransaction } from '../index';

const noBreakSpace = '\u{A0}';

it('gives the amounts and the problems of a document in which a field is wrong', () => {
  const { problems, amounts } = reviewTransaction({
    template: 'invoice/transaction-details/0003',
    currency: 'JPY',
    title: '\0',
    items: [{ unitCost: '64', quantity: '1' }],
    helpLink: 'Help Desk',
  });

  expect(problems.map(({ path }) => path)).toStrictEqual([['title'], ['helpLink']]);
  expect(amounts.gross.replaceAll(noBreakSpace, ' ')).toBe('-¥64 JPY');
});
