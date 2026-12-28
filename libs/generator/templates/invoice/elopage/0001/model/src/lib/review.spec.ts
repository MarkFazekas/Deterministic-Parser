import { describe, expect, it } from 'vitest';

import { elopage0001, type InvoiceDraft, reviewInvoice } from '../index';

const draft: InvoiceDraft = {
  template: 'invoice/elopage/0001',
  currency: 'EUR',
  issueDate: '2026-12-27',
  items: [{ description: 'Course', unitCost: '100', quantity: '2', discount: '50' }],
  taxRate: '10',
};

function problemsOf(changes: Partial<InvoiceDraft>): string[] {
  return reviewInvoice({ ...draft, ...changes }).problems.map(({ path, message }) => `${path.join('.')}: ${message}`);
}

describe('reviewInvoice', () => {
  it('gives the amounts and the dates that a valid invoice prints', () => {
    const { problems, amounts, dates } = reviewInvoice(draft);
    const { values } = elopage0001.present(elopage0001.inputSchema.parse(draft));

    expect(problems).toStrictEqual([]);
    expect(amounts.total).toBe('165,00 €');
    expect(values).toMatchObject({ ...amounts, ...dates });
  });

  it('calculates although other fields are wrong', () => {
    const { problems, amounts, dates } = reviewInvoice({ ...draft, sellerName: '\0', issueDate: 'today' });

    expect(problems.map(({ path }) => path)).toStrictEqual([['sellerName'], ['issueDate']]);
    expect(amounts.total).toBe('165,00 €');
    expect(dates.issueDate).toBe('');
  });

  it('finds what contradicts another field although a third one is wrong', () => {
    expect(problemsOf({ sellerName: '\0', cancelledInvoiceNumber: '1' })).toStrictEqual([
      'sellerName: Must not contain control characters or broken Unicode',
      'cancelledInvoiceNumber: Is only printed on a cancellation',
    ]);
  });

  it('does not ask for a value that is there but wrong', () => {
    expect(problemsOf({ taxRate: '0', reverseChargeCountry: 'Testland', reverseChargeRate: 'x' })).toStrictEqual([
      expect.stringMatching(/^reverseChargeRate: Must be a number/),
    ]);
  });

  it('compares a discount only with a price that it knows', () => {
    const items = [
      { unitCost: '1,000', quantity: '1', discount: '5' },
      { unitCost: '1', quantity: '1', discount: '5' },
    ];

    expect(problemsOf({ items })).toStrictEqual([
      expect.stringMatching(/^items\.0\.unitCost: Must be a number/),
      'items.1.discount: Must not be larger than the price of the item, which is 1.00',
    ]);
  });
});
