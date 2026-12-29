import { describe, expect, it } from 'vitest';

import { type InvoiceDraft, reviewInvoice, thrivecart0001 } from '../index';

const draft: InvoiceDraft = {
  template: 'invoice/thrivecart/0001',
  currency: 'USD',
  issueDate: '2027-03-09',
  items: [{ description: 'Pottery', price: '64' }],
  taxRate: '20',
};

describe('reviewInvoice', () => {
  it('gives the amounts and the date that a valid invoice prints', () => {
    const { problems, amounts, issueDate } = reviewInvoice(draft);
    const { values } = thrivecart0001.present(thrivecart0001.inputSchema.parse(draft));

    expect(problems).toStrictEqual([]);
    expect(amounts.total).toBe('$76.80');
    expect(values).toMatchObject({ ...amounts, issueDate });
  });

  it('calculates and checks although other fields are wrong', () => {
    const { problems, amounts } = reviewInvoice({
      ...draft,
      sellerName: '\0',
      items: [{ price: '64' }, { price: 'ten', laterPrice: '1.005' }],
    });

    expect(problems.map(({ path }) => path.join('.'))).toStrictEqual([
      'sellerName',
      'items.1.price',
      'items.1.laterPrice',
    ]);
    expect(amounts.total).toBe('$76.80');
  });
});
