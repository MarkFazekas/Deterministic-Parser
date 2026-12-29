import { describe, expect, it } from 'vitest';

import { type InvoiceDraft, reviewInvoice, woocommerce0001 } from '../index';

const draft: InvoiceDraft = {
  template: 'invoice/woocommerce/0001',
  currency: 'USD',
  issueDate: '2027-03-09',
  items: [{ description: 'Clay teapot', price: '73' }],
};

describe('reviewInvoice', () => {
  it('gives the amounts and the dates that a valid invoice prints', () => {
    const { problems, amounts, dates } = reviewInvoice(draft);
    const { values } = woocommerce0001.present(woocommerce0001.inputSchema.parse(draft));

    expect(problems).toStrictEqual([]);
    expect(amounts.total).toBe('73.00 $');
    expect(values).toMatchObject({ ...amounts, ...dates });
  });

  it('calculates and checks although other fields are wrong', () => {
    const { problems, amounts } = reviewInvoice({
      ...draft,
      sellerName: '\0',
      items: [{ price: '73' }, { price: 'ten' }, { price: '1.005' }],
    });

    expect(problems.map(({ path }) => path.join('.'))).toStrictEqual(['sellerName', 'items.1.price', 'items.2.price']);
    expect(amounts.total).toBe('74.01 $');
  });
});
