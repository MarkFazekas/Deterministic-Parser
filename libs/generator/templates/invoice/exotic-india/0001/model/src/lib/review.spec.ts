import { describe, expect, it } from 'vitest';

import { exoticIndia0001, type InvoiceDraft, reviewInvoice } from '../index';

const draft: InvoiceDraft = {
  template: 'invoice/exotic-india/0001',
  currency: 'USD',
  issueDate: '2027-03-09',
  items: [{ description: 'Teapot', unitCost: '12.35', quantity: '4' }],
  discount: '9',
};

describe('reviewInvoice', () => {
  it('gives the amounts and the date that a valid invoice prints', () => {
    const { problems, amounts, issueDate } = reviewInvoice(draft);
    const { values } = exoticIndia0001.present(exoticIndia0001.inputSchema.parse(draft));

    expect(problems).toStrictEqual([]);
    expect(amounts.total).toBe('$40.40');
    expect(values).toMatchObject({ ...amounts, issueDate });
  });

  it('calculates although other fields are wrong', () => {
    const { problems, amounts, issueDate } = reviewInvoice({ ...draft, clientName: '\0', issueDate: 'today' });

    expect(problems.map(({ path }) => path)).toStrictEqual([['clientName'], ['issueDate']]);
    expect(amounts.total).toBe('$40.40');
    expect(issueDate).toBe('');
  });

  it('shows a total of zero while the discount is too large', () => {
    const { problems, amounts } = reviewInvoice({ ...draft, discount: '90.005' });

    expect(problems.map(({ message }) => message)).toStrictEqual([
      'Must not have more than 2 decimals, like every amount in USD',
      'Must not be larger than the sum of the items, which is 49.4',
    ]);
    expect(amounts.total).toBe('$0');
  });

  it('does not compare the discount with the sum of wrong items', () => {
    const { problems } = reviewInvoice({ ...draft, items: [{ unitCost: 'x', quantity: '1' }] });

    expect(problems.map(({ path }) => path)).toStrictEqual([['items', 0, 'unitCost']]);
  });
});
