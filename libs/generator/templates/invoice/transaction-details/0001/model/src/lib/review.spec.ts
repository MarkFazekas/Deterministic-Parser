import { describe, expect, it } from 'vitest';

import { reviewTransaction, transactionDetails0001, type TransactionDraft } from '../index';

const noBreakSpace = '\u{A0}';

/** An amount with the spaces that it is printed with. */
function keepTogether(amount: string): string {
  return amount.replaceAll(' ', () => noBreakSpace);
}

const draft: TransactionDraft = {
  template: 'invoice/transaction-details/0001',
  currency: 'USD',
  transactionDate: '2027-03-09',
  items: [{ unitCost: '64', quantity: '1' }],
  discount: '12.80',
};

function pathsOf(changes: Partial<TransactionDraft>): string[] {
  return reviewTransaction({ ...draft, ...changes }).problems.map(({ path }) => path.join('.'));
}

describe('reviewTransaction', () => {
  it('gives the amounts that a valid document prints, and the dates', () => {
    const { problems, amounts, dates } = reviewTransaction(draft);
    const { values } = transactionDetails0001.present(transactionDetails0001.inputSchema.parse(draft));

    expect(problems).toStrictEqual([]);
    expect(amounts.gross).toBe(keepTogether('-$51,20 USD'));
    expect(values).toMatchObject({ gross: amounts.gross, net: amounts.net, rows: amounts.rows });
    expect(dates).toStrictEqual({ transactionDate: '09 March 2027', activities: [] });
  });

  it('calculates and checks although other fields are wrong', () => {
    expect(reviewTransaction({ ...draft, title: '\0' }).amounts.gross).toBe(keepTogether('-$51,20 USD'));
    expect(pathsOf({ title: '\0', discount: '70', amount: '5' })).toStrictEqual(['title', 'amount', 'discount']);
  });

  it('never makes a negative sum of a discount that is too large', () => {
    expect(reviewTransaction({ ...draft, discount: '70' }).amounts.gross).toBe(keepTogether('$0,00 USD'));
  });

  it('does not compare the discount with a wrong price', () => {
    expect(pathsOf({ items: [{ unitCost: '1,000' }] })).toStrictEqual(['items.0.unitCost']);
  });
});
