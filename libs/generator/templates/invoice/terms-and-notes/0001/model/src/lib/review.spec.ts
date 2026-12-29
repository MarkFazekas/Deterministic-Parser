import { describe, expect, it } from 'vitest';

import { type ReceiptDraft, reviewReceipt, termsAndNotes0001 } from '../index';

const draft: ReceiptDraft = {
  template: 'invoice/terms-and-notes/0001',
  currency: 'USD',
  paidDate: '2027-03-09',
  items: [{ description: 'Pottery', unitCost: '12.5', quantity: '40' }],
  discount: '20',
};

function pathsOf(changes: Partial<ReceiptDraft>): string[] {
  return reviewReceipt({ ...draft, ...changes }).problems.map(({ path }) => path.join('.'));
}

describe('reviewReceipt', () => {
  it('gives the amounts and the date that a valid receipt prints', () => {
    const { problems, amounts, paidDate } = reviewReceipt(draft);
    const { values } = termsAndNotes0001.present(termsAndNotes0001.inputSchema.parse(draft));

    expect(problems).toStrictEqual([]);
    expect(amounts.total).toBe('$480.00');
    expect(values).toMatchObject({ ...amounts, paidDate });
  });

  it('calculates and checks although other fields are wrong', () => {
    expect(reviewReceipt({ ...draft, terms: '\0' }).amounts.total).toBe('$480.00');
    expect(pathsOf({ terms: '\0', discount: '600' })).toStrictEqual(['terms', 'discount']);
  });

  it('never makes a negative total of a discount that is too large', () => {
    expect(reviewReceipt({ ...draft, discount: '600' }).amounts.total).toBe('$0.00');
  });

  it('does not compare the discount with a wrong item', () => {
    expect(pathsOf({ items: [{ unitCost: '1,000', quantity: '1' }] })).toStrictEqual(['items.0.unitCost']);
  });
});
