import { describe, expect, it } from 'vitest';

import { type InvoiceDraft, reviewInvoice, roundedTable0001 } from '../index';

const draft: InvoiceDraft = {
  template: 'invoice/rounded-table/0001',
  currency: 'EUR',
  issueDate: '2027-03-09',
  items: [{ description: 'Oak bench', unitCost: '64' }],
  taxRate: '25',
};

describe('reviewInvoice', () => {
  it('gives the amounts and the dates that a valid invoice prints', () => {
    const { problems, amounts, dates } = reviewInvoice(draft);
    const { values } = roundedTable0001.present(roundedTable0001.inputSchema.parse(draft));

    expect(problems).toStrictEqual([]);
    expect(amounts.total).toBe('€80.00');
    expect(values).toMatchObject({ net: amounts.net, tax: amounts.tax, total: amounts.total, ...dates });
  });

  it('calculates and checks although other fields are wrong', () => {
    const { problems, amounts } = reviewInvoice({
      ...draft,
      sellerName: '\0',
      originalInvoiceNumber: 'BW-270398',
      items: [{ unitCost: '64' }, { unitCost: 'ten' }],
    });

    expect(problems.map(({ path }) => path.join('.'))).toStrictEqual([
      'items.1.unitCost',
      'sellerName',
      'originalInvoiceNumber',
    ]);
    expect(amounts.total).toBe('€80.00');
  });
});
