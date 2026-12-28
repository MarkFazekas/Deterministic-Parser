import { describe, expect, it } from 'vitest';

import { purchaseConfirmed0001, type ReceiptDraft, reviewReceipt } from '../index';

const draft: ReceiptDraft = {
  template: 'invoice/purchase-confirmed/0001',
  currency: 'USD',
  purchaseDate: '2027-03-09',
  price: '64',
  discount: '12.80',
  taxRate: '20',
};

function pathsOf(changes: Partial<ReceiptDraft>): string[] {
  return reviewReceipt({ ...draft, ...changes }).problems.map(({ path }) => path.join('.'));
}

describe('reviewReceipt', () => {
  it('gives the amounts and the date that a valid receipt prints', () => {
    const { problems, amounts, purchaseDate } = reviewReceipt(draft);
    const { values } = purchaseConfirmed0001.present(purchaseConfirmed0001.inputSchema.parse(draft));

    expect(problems).toStrictEqual([]);
    expect(amounts.total).toBe('$61.44');
    expect(values).toMatchObject({ ...amounts, purchaseDate });
  });

  it('calculates and checks although other fields are wrong', () => {
    expect(reviewReceipt({ ...draft, sellerName: '\0' }).amounts.total).toBe('$61.44');
    expect(pathsOf({ sellerName: '\0', discount: '70' })).toStrictEqual(['sellerName', 'discount']);
  });

  it('never makes a negative total of a discount that is too large', () => {
    expect(reviewReceipt({ ...draft, discount: '70' }).amounts.total).toBe('$0.00');
  });

  it('does not compare the discount with a wrong price', () => {
    expect(pathsOf({ price: '1,000' })).toStrictEqual(['price']);
  });
});
