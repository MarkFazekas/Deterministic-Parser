import { describe, expect, it } from 'vitest';

import { type InvoiceDraft, reviewInvoice, wiseClassic0001 } from '../index';

const draft: InvoiceDraft = {
  template: 'invoice/wise-classic/0001',
  currency: 'USD',
  issueDate: '2026-12-27',
  items: [
    { description: 'Widget', unitCost: '12.5', quantity: '40' },
    { description: 'Hourly work', unitCost: '95', quantity: '7.5' },
  ],
  discount: '50',
  taxRate: '10',
};

function problemsOf(changes: Partial<InvoiceDraft>): string[] {
  return reviewInvoice({ ...draft, ...changes }).problems.map(({ path, message }) => `${path.join('.')}: ${message}`);
}

describe('reviewInvoice', () => {
  it('gives the amounts and the date that a valid invoice prints', () => {
    const { problems, amounts, issueDate } = reviewInvoice(draft);
    const { values } = wiseClassic0001.present(wiseClassic0001.inputSchema.parse(draft));

    expect(problems).toStrictEqual([]);
    expect(amounts.total).toBe('$1,278.75');
    expect(values).toMatchObject({ ...amounts, issueDate });
  });

  it('calculates although other fields are wrong', () => {
    const { problems, amounts, issueDate } = reviewInvoice({ ...draft, sellerName: '\0', issueDate: 'today' });

    expect(problems.map(({ path }) => path)).toStrictEqual([['sellerName'], ['issueDate']]);
    expect(amounts.total).toBe('$1,278.75');
    expect(issueDate).toBe('');
  });

  it('finds a wrong discount although other fields are wrong', () => {
    expect(problemsOf({ terms: '\0', discount: '2000.005' })).toStrictEqual([
      'terms: Must not contain control characters or broken Unicode',
      'discount: Must not have more than 2 decimals, like every amount in USD',
      'discount: Must not be larger than the subtotal, which is 1212.50',
    ]);
  });

  it('does not compare the discount with the subtotal of wrong items', () => {
    expect(problemsOf({ items: [{ unitCost: '1,000', quantity: '1' }] })).toStrictEqual([
      expect.stringMatching(/^items\.0\.unitCost: Must be a number/),
    ]);
  });
});
