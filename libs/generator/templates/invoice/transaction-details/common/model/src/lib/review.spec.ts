import { expect, it } from 'vitest';

import { reviewPayment, splitHelp } from '../index';

const input = {
  currency: 'USD',
  providerName: 'Example Pay',
  transactionDate: '2027-03-09',
  timeZone: '',
  items: [{ productNumber: '', description: '', unitCost: '64', quantity: '1' }],
  salesTax: '0',
  shipping: '0',
  handling: '0',
  insurance: '0',
  discount: '70',
  fee: '0.005',
  helpNote: 'Visit the Help Desk.',
  helpLink: 'Help Centre',
} as const;

it('finds the problems that need more than one field', () => {
  const { problems, amounts, transactionDate } = reviewPayment({ problems: [], input });

  expect(problems.map(({ path }) => path)).toStrictEqual([['fee'], ['discount'], ['helpLink']]);
  expect(amounts.rows.at(-1)?.name).toBe('Net Amount');
  expect(transactionDate).toBe('09 March 2027');
});

it('does not compare the discount with a price that is wrong', () => {
  const wrongPrice = { path: ['items', 0, 'unitCost'], message: 'Must be a number' };
  const { problems } = reviewPayment({ problems: [wrongPrice], input: { ...input, fee: '0' } });

  expect(problems.map(({ path }) => path)).toStrictEqual([['items', 0, 'unitCost'], ['helpLink']]);
});

it('splits the text about help where its link occurs first', () => {
  expect(splitHelp({ helpNote: 'The Help Desk helps. Help Desk hours vary.', helpLink: 'Help Desk' })).toStrictEqual({
    before: 'The ',
    link: 'Help Desk',
    after: ' helps. Help Desk hours vary.',
  });
});
