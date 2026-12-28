import { describe, expect, it } from 'vitest';

import { type ReceiptDraft, reviewReceipt, teachable0001 } from '../index';

const draft: ReceiptDraft = {
  template: 'invoice/teachable/0001',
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
  it('gives the amounts that a valid receipt prints, and the dates', () => {
    const { problems, amounts, dates } = reviewReceipt(draft);
    const { values } = teachable0001.present(teachable0001.inputSchema.parse(draft));

    expect(problems).toStrictEqual([]);
    expect(amounts.total).toBe('$61.44');
    expect(values).toMatchObject(amounts);
    expect(dates).toStrictEqual({ purchaseDate: '09 Mar 2027', issueDate: '' });
  });

  it('calculates and checks although other fields are wrong', () => {
    expect(reviewReceipt({ ...draft, schoolName: '\0' }).amounts.total).toBe('$61.44');
    expect(pathsOf({ schoolName: '\0', discount: '70', reverseCharge: true })).toStrictEqual([
      'schoolName',
      'discount',
      'taxRate',
    ]);
  });

  it('never makes a negative total of a discount that is too large', () => {
    expect(reviewReceipt({ ...draft, discount: '70' }).amounts.total).toBe('$0');
  });

  it('does not compare the discount with a wrong price', () => {
    expect(pathsOf({ price: '1,000' })).toStrictEqual(['price']);
  });
});
