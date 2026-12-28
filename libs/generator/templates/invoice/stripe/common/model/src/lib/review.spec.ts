import { describe, expect, it } from 'vitest';

import { type InvoiceDraft, makeReview, makeTemplate } from '../index';

const template = makeTemplate({
  version: '0001',
  period: 'now',
  measures: '',
  hasPaymentHistory: false,
  isAmountAsWideAsTotal: false,
});
const reviewInvoice = makeReview(template.id);

const draft: InvoiceDraft = {
  template: 'invoice/stripe/0001',
  currency: 'USD',
  issueDate: '2027-03-09',
  items: [
    { description: 'Widget', unitCost: '12.5', quantity: '40' },
    { description: 'Hourly work', unitCost: '95', quantity: '7.5' },
  ],
  discount: '50',
  taxRate: '10',
};

function pathsOf(changes: Partial<InvoiceDraft>): string[] {
  return reviewInvoice({ ...draft, ...changes }).problems.map(({ path }) => path.join('.'));
}

describe('the review', () => {
  it('gives the amounts that a valid invoice prints, and the dates', () => {
    const { problems, amounts, dates } = reviewInvoice(draft);
    const { values } = template.present(template.inputSchema.parse(draft));

    expect(problems).toStrictEqual([]);
    expect(amounts.amountDue).toBe('$1,278.75 USD');
    expect(values).toMatchObject(amounts);
    expect(dates).toStrictEqual({ issueDate: 'March 9, 2027', dueDate: '', paidDate: '' });
  });

  it('calculates although other fields are wrong', () => {
    const { problems, amounts, dates } = reviewInvoice({ ...draft, sellerName: '\0', issueDate: 'today' });

    expect(problems.map(({ path }) => path)).toStrictEqual([['issueDate'], ['sellerName']]);
    expect(amounts.amountDue).toBe('$1,278.75 USD');
    expect(dates.issueDate).toBe('');
  });

  it('finds a wrong discount and a needless tax rate although other fields are wrong', () => {
    expect(pathsOf({ memo: '\0', discount: '2000.005', reverseCharge: true })).toStrictEqual([
      'memo',
      'discount',
      'taxRate',
      'discount',
    ]);
  });

  it('does not compare the discount with the subtotal of wrong items', () => {
    expect(pathsOf({ items: [{ unitCost: '1,000', quantity: '1' }] })).toStrictEqual(['items.0.unitCost']);
  });
});
