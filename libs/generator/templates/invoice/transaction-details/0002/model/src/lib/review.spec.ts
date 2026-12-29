import { describe, expect, it } from 'vitest';

import { reviewTransaction, type TransactionDraft } from '../index';

const noBreakSpace = '\u{A0}';

const draft: TransactionDraft = {
  template: 'invoice/transaction-details/0002',
  currency: 'USD',
  transactionDate: '2027-03-09',
  items: [{ unitCost: '64', quantity: '1' }],
  discount: '12.80',
};

function pathsOf(changes: Partial<TransactionDraft>): string[] {
  return reviewTransaction({ ...draft, ...changes }).problems.map(({ path }) => path.join('.'));
}

describe('reviewTransaction', () => {
  it('gives the amounts and the date, also when another field is wrong', () => {
    const { problems, amounts, transactionDate } = reviewTransaction({ ...draft, title: '\0' });

    expect(problems.map(({ path }) => path)).toStrictEqual([['title']]);
    expect(amounts.gross.replaceAll(noBreakSpace, ' ')).toBe('-$51,20 USD');
    expect(transactionDate).toBe('09 March 2027');
  });

  it('compares the discount only with prices that are right', () => {
    expect(pathsOf({ discount: '70' })).toStrictEqual(['discount']);
    expect(pathsOf({ items: [{ unitCost: '1,000' }] })).toStrictEqual(['items.0.unitCost']);
  });
});
