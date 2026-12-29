import { describe, expect, it } from 'vitest';

import { linkedin0001 } from '../index';

const required = { template: 'invoice/linkedin/0001', currency: 'EUR' };

function present(fields: object): unknown {
  return linkedin0001.present(linkedin0001.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = linkedin0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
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
      fields: { items: [{ unitCost: '5', quantity: '1' }], discount: '1.005' },
      problem: 'discount: Must not have more than 2 decimals, like every amount in EUR',
    },
    {
      fields: { items: [{ unitCost: '5', quantity: '2' }], discount: '10.01' },
      problem: 'discount: Must not be larger than the sum of the items, which is 10.00',
    },
  ])('says what is wrong with $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([problem]);
  });

  it('does not compare a discount with invalid items', () => {
    expect(problems({ items: [{ unitCost: 'ten' }], discount: '5' })).toStrictEqual([
      expect.stringMatching(/^items\.0\.unitCost: Must be a/),
    ]);
  });
});

describe('presentation', () => {
  it('prints an invoice as the original does', () => {
    const subscription = {
      sellerName: 'Brightwater Networks Ltd.',
      effectiveDate: '2027-03-09',
      transactionDate: '2027-11-20',
      items: [
        { description: 'Design Library\nMarch 9 to June 8, 2027', unitCost: '1250', quantity: '2.0' },
        { unitCost: '10.5550', quantity: '1.5' },
      ],
      discount: '12.5',
      renewalNote: 'It ends on the [billing page].',
      helpNote: '[Help] is near.',
    };

    expect(present(subscription)).toMatchObject({
      title: 'Tax Invoice from Brightwater Networks Ltd.',
      values: {
        logo: '',
        effectiveDate: '3/9/2027',
        transactionDate: '11/20/2027',
        items: [
          {
            lines: ['Design Library', 'March 9 to June 8, 2027'],
            unitCost: 'EUR1,250.00',
            quantity: '2',
            amount: 'EUR2,500.00',
          },
          { lines: [''], unitCost: 'EUR10.555', quantity: '1.5', amount: 'EUR15.83' },
        ],
        discount: '-EUR12.50',
        subtotal: 'EUR2,503.33',
        taxRate: '0%',
        tax: 'EUR0.00',
        total: 'EUR2,503.33',
        balance: 'EUR0.00',
        renewalNote: [
          { text: 'It ends on the ', isLink: false },
          { text: 'billing page', isLink: true },
          { text: '.', isLink: false },
        ],
        helpNote: [
          { text: 'Help', isLink: true },
          { text: ' is near.', isLink: false },
        ],
        isReverseCharge: true,
      },
    });
  });

  it('prints an empty invoice as zero, without dates, a discount and notes', () => {
    expect(present({})).toMatchObject({
      title: 'Tax Invoice',
      values: { effectiveDate: '', items: [], discount: '', total: 'EUR0.00', renewalNote: [], helpNote: [] },
    });
  });

  it('adds the tax to the subtotal, rounded half away from zero', () => {
    const items = [{ unitCost: '10.10', quantity: '1' }];

    expect(present({ items, discount: '0.10', taxRate: '8.25' })).toMatchObject({
      values: { subtotal: 'EUR10.00', taxRate: '8.25%', tax: 'EUR0.83', total: 'EUR10.83', isReverseCharge: false },
    });
  });

  it.each([
    { currency: 'USD', unitCost: 'USD1,234.50', total: 'USD1,234.50' },
    { currency: 'JPY', unitCost: 'JPY1,234.5', total: 'JPY1,235' },
    { currency: 'KWD', unitCost: 'KWD1,234.500', total: 'KWD1,234.500' },
  ])('prints $total with the code and the decimals of the currency', ({ currency, unitCost, total }) => {
    expect(present({ currency, items: [{ unitCost: '1234.5', quantity: '1' }] })).toMatchObject({
      values: { items: [{ unitCost, amount: total }], total },
    });
  });
});
