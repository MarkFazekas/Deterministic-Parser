import { describe, expect, it } from 'vitest';

import { type InvoiceDraft, reviewInvoice, shiftNetwork0001 } from '../index';

const draft: InvoiceDraft = {
  template: 'invoice/shift-network/0001',
  currency: 'USD',
  issueDate: '2027-03-09',
  dueDate: '2027-04-10',
  items: [{ description: 'Course', unitCost: '12.5', quantity: '48' }],
  payments: [{ date: '2027-03-09', method: 'Cash', amount: '60' }],
};

describe('reviewInvoice', () => {
  it('gives the amounts and the dates that a valid invoice prints', () => {
    const { problems, amounts, dates } = reviewInvoice(draft);
    const { values } = shiftNetwork0001.present(shiftNetwork0001.inputSchema.parse(draft));

    expect(problems).toStrictEqual([]);
    expect(amounts.outstanding).toBe('$540.00');
    expect(values).toMatchObject({
      ...amounts,
      ...dates,
      payments: [{ date: dates.payments[0], amount: amounts.payments[0] }],
    });
  });

  it('calculates although other fields are wrong', () => {
    const { problems, amounts, dates } = reviewInvoice({ ...draft, sellerName: '\0', issueDate: 'today' });

    expect(problems.map(({ path }) => path)).toStrictEqual([['sellerName'], ['issueDate']]);
    expect(amounts.purchases).toBe('$600.00');
    expect(dates).toMatchObject({ issueDate: '', dueDate: '04/10/2027' });
  });

  it('finds a payment with too many decimals although other fields are wrong', () => {
    const { problems } = reviewInvoice({
      ...draft,
      clientName: '\0',
      payments: [{ amount: 'x' }, { amount: '5.005' }],
    });

    expect(problems.map(({ path }) => path.join('.'))).toStrictEqual([
      'clientName',
      'payments.0.amount',
      'payments.1.amount',
    ]);
  });
});
