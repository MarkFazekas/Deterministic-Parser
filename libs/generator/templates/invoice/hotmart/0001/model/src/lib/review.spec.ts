import { describe, expect, it } from 'vitest';

import { hotmart0001, type InvoiceDraft, reviewInvoice } from '../index';

const draft: InvoiceDraft = {
  template: 'invoice/hotmart/0001',
  currency: 'EUR',
  purchaseDate: '2027-03-14',
  issueDate: '2027-03-15',
  items: [{ description: 'Course', unitCost: '12.5', quantity: '40' }],
  taxRate: '10',
  installmentFee: '5',
};

describe('reviewInvoice', () => {
  it('gives the amounts and the dates that a valid invoice prints', () => {
    const { problems, amounts, dates } = reviewInvoice(draft);
    const { values } = hotmart0001.present(hotmart0001.inputSchema.parse(draft));

    expect(problems).toStrictEqual([]);
    expect(amounts.total).toBe('€ 555.00');
    expect(values).toMatchObject({ ...amounts, ...dates });
  });

  it('calculates although other fields are wrong', () => {
    const { problems, amounts, dates } = reviewInvoice({ ...draft, sellerName: '\0', issueDate: 'today' });

    expect(problems.map(({ path }) => path)).toStrictEqual([['sellerName'], ['issueDate']]);
    expect(amounts.total).toBe('€ 555.00');
    expect(dates).toStrictEqual({ purchaseDate: '14/03/2027', issueDate: '' });
  });

  it('finds a wrong fee although other fields are wrong', () => {
    const { problems } = reviewInvoice({ ...draft, taxNote: '\0', installmentFee: '5.005' });

    expect(problems.map(({ path, message }) => `${path.join('.')}: ${message}`)).toStrictEqual([
      'taxNote: Must not contain control characters or broken Unicode',
      'installmentFee: Must not have more than 2 decimals, like every amount in EUR',
    ]);
  });
});
