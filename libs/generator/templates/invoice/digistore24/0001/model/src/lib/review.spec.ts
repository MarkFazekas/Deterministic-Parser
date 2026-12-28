import { describe, expect, it } from 'vitest';

import { digistore240001, type InvoiceDraft, reviewInvoice } from '../index';

const draft: InvoiceDraft = {
  template: 'invoice/digistore24/0001',
  currency: 'USD',
  issueDate: '2027-03-14',
  serviceDate: '2027-03-15',
  items: [{ description: 'Course', unitCost: '12.5', quantity: '40' }],
  discount: '60',
  taxRate: '10',
};

function problemsOf(changes: Partial<InvoiceDraft>): string[] {
  return reviewInvoice({ ...draft, ...changes }).problems.map(({ path, message }) => `${path.join('.')}: ${message}`);
}

describe('reviewInvoice', () => {
  it('gives the amounts and the dates that a valid invoice prints', () => {
    const { problems, amounts, dates } = reviewInvoice(draft);
    const { values } = digistore240001.present(digistore240001.inputSchema.parse(draft));

    expect(problems).toStrictEqual([]);
    expect(amounts.total).toBe('USD 484.00');
    expect(values).toMatchObject({ ...amounts, ...dates });
  });

  it('calculates although other fields are wrong', () => {
    const { problems, amounts, dates } = reviewInvoice({ ...draft, sellerName: '\0', issueDate: 'today' });

    expect(problems.map(({ path }) => path)).toStrictEqual([['sellerName'], ['issueDate']]);
    expect(amounts.total).toBe('USD 484.00');
    expect(dates).toStrictEqual({ issueDate: '', serviceDate: '03/15/2027' });
  });

  it('names the amounts by the kind of the invoice', () => {
    expect(reviewInvoice(draft).labels.total).toBe('Total sum');
    expect(reviewInvoice({ ...draft, settings: { invoiceKind: 'credit-note' } }).labels.total).toBe('Payout amount');
  });

  it('finds a wrong discount although other fields are wrong', () => {
    expect(problemsOf({ notes: '\0', discount: '2000.005' })).toStrictEqual([
      'notes: Must not contain control characters or broken Unicode',
      'discount: Must not have more than 2 decimals, like every amount in USD',
      'discount: Must not be larger than the sum of the items, which is 500.00',
    ]);
  });

  it('does not compare the discount with the sum of wrong items', () => {
    expect(problemsOf({ items: [{ unitCost: '2,345', quantity: '1' }] })).toStrictEqual([
      expect.stringMatching(/^items\.0\.unitCost: Must be a number/),
    ]);
  });
});
