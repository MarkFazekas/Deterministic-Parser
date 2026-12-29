import { describe, expect, it } from 'vitest';

import { type InvoiceDraft, linkedin0001, reviewInvoice } from '../index';

const draft: InvoiceDraft = {
  template: 'invoice/linkedin/0001',
  currency: 'EUR',
  effectiveDate: '2027-03-09',
  offerEndDate: '2027-06-09',
  items: [{ description: 'Premium Plan', unitCost: '12.5', quantity: '40' }],
  discount: '20',
};

function pathsOf(changes: Partial<InvoiceDraft>): string[] {
  return reviewInvoice({ ...draft, ...changes }).problems.map(({ path }) => path.join('.'));
}

describe('reviewInvoice', () => {
  it('gives the amounts and the dates that a valid invoice prints', () => {
    const { problems, amounts, dates } = reviewInvoice(draft);
    const { values } = linkedin0001.present(linkedin0001.inputSchema.parse(draft));

    expect(problems).toStrictEqual([]);
    expect(amounts.total).toBe('EUR480.00');
    expect(values).toMatchObject({ total: amounts.total, subtotal: amounts.subtotal, ...dates });
  });

  it('calculates and checks although other fields are wrong', () => {
    expect(reviewInvoice({ ...draft, customerName: '\0' }).amounts.total).toBe('EUR480.00');
    expect(pathsOf({ customerName: '\0', discount: '600', renewalPrice: '0.001' })).toStrictEqual([
      'customerName',
      'renewalPrice',
      'discount',
    ]);
  });

  it('never makes a negative total of a discount that is too large', () => {
    expect(reviewInvoice({ ...draft, discount: '600' }).amounts.total).toBe('EUR0.00');
  });

  it('does not compare the discount with a wrong item', () => {
    expect(pathsOf({ items: [{ unitCost: '1,000', quantity: '1' }] })).toStrictEqual(['items.0.unitCost']);
  });
});
