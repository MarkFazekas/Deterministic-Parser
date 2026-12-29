import { describe, expect, it } from 'vitest';

import { termsAndNotes0001 } from '../index';

const required = { template: 'invoice/terms-and-notes/0001', currency: 'USD' };

function present(fields: object): unknown {
  return termsAndNotes0001.present(termsAndNotes0001.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = termsAndNotes0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
  return issues.map(({ path, message }) => `${path.join('.')}: ${message}`);
}

describe('input', () => {
  it('needs only the template name and the currency', () => {
    expect(problems({})).toStrictEqual([]);
    expect(problems({ template: undefined, currency: undefined })).toStrictEqual([
      expect.stringMatching(/^template: /),
      'currency: Must be the code of an active currency, such as "USD"',
    ]);
  });

  it.each([
    { fields: { items: {} }, problem: 'items: Must be a list of items in square brackets' },
    {
      fields: { items: ['Widget'] },
      problem: 'items.0: Must be an item in curly brackets, such as { "description": "Widget", "unitCost": "5" }',
    },
    {
      fields: { settings: 1 },
      problem: 'settings: Must be settings in curly brackets, such as { "showTotal": false }',
    },
    { fields: { settings: { showTotal: 'no' } }, problem: 'settings.showTotal: Must be true or false, without quotes' },
    {
      fields: { items: [{ unitCost: '5', quantity: '1' }], discount: '1.005' },
      problem: 'discount: Must not have more than 2 decimals, like every amount in USD',
    },
    {
      fields: { items: [{ unitCost: '5', quantity: '2' }], discount: '10.01' },
      problem: 'discount: Must not be larger than the sum of the items, which is 10.00',
    },
  ])('says what is wrong with $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([problem]);
  });

  it('rejects a tax, which no original shows', () => {
    expect(problems({ taxRate: '20' })).toHaveLength(1);
  });

  it('does not compare a discount with invalid items', () => {
    expect(problems({ items: [{ unitCost: 'ten' }], discount: '5' })).toStrictEqual([
      expect.stringMatching(/^items\.0\.unitCost: Must be a/),
    ]);
  });
});

describe('presentation', () => {
  it('prints a receipt as the original does', () => {
    const sale = {
      receiptNumber: 'RCT-20417',
      paidDate: '2027-03-09',
      items: [
        { description: 'Pottery at Home', unitCost: '1250', quantity: '2.0' },
        { unitCost: '10.5550', quantity: '1.5' },
      ],
      discount: '12.5',
    };

    expect(present(sale)).toMatchObject({
      title: 'Receipt RCT-20417',
      values: {
        logo: '',
        paidDate: 'March 9, 2027',
        items: [
          { description: 'Pottery at Home', unitCost: '$1,250.00', quantity: '2', amount: '$2,500.00' },
          { description: '', unitCost: '$10.555', quantity: '1.5', amount: '$15.83' },
        ],
        totals: [
          { name: 'Subtotal', value: '$2,515.83', hasRule: false },
          { name: 'Discount', value: '-$12.50', hasRule: true },
          { name: 'Total (USD)', value: '$2,503.33', hasRule: true },
        ],
        total: '$2,503.33',
      },
    });
  });

  it('prints an empty receipt as zero, without a date and a discount', () => {
    expect(present({})).toMatchObject({
      title: 'Receipt',
      values: { paidDate: '', items: [], totals: [{ name: 'Subtotal' }, { name: 'Total (USD)' }], total: '$0.00' },
    });
  });

  it('leaves out the total above the amount paid', () => {
    expect(present({ settings: { showTotal: false } })).toMatchObject({
      values: { totals: [{ name: 'Subtotal', value: '$0.00', hasRule: true }], total: '$0.00' },
    });
  });

  it.each([
    { paidDate: '2027-05-01', printed: 'May 1, 2027' },
    { paidDate: '2027-10-20', printed: 'October 20, 2027' },
  ])('prints $paidDate as $printed', ({ paidDate, printed }) => {
    expect(present({ paidDate })).toMatchObject({ values: { paidDate: printed } });
  });

  it.each([
    { currency: 'EUR', unitCost: '€1,234.50', total: '€1,234.50' },
    { currency: 'JPY', unitCost: '¥1,234.5', total: '¥1,235' },
    { currency: 'KWD', unitCost: 'KWD 1,234.500', total: 'KWD 1,234.500' },
  ])('prints $total with the decimals of the currency', ({ currency, unitCost, total }) => {
    expect(present({ currency, items: [{ unitCost: '1234.5', quantity: '1' }] })).toMatchObject({
      values: { items: [{ unitCost, amount: total }], total },
    });
  });
});
