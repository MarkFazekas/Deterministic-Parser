import { describe, expect, it } from 'vitest';

import { teachable0001 } from '../index';

const required = { template: 'invoice/teachable/0001', currency: 'USD' };

function present(fields: object): unknown {
  return teachable0001.present(teachable0001.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = teachable0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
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
    { fields: { orderNumber: '1'.repeat(101) }, problem: 'orderNumber: Must have at most 100 characters' },
    { fields: { reverseCharge: 'yes' }, problem: 'reverseCharge: Must be true or false, without quotes' },
    {
      fields: { settings: { numberLabel: 'Number' } },
      problem: 'settings.numberLabel: Must be "Order Number" or "Invoice Number"',
    },
    {
      fields: { settings: { schoolNameOnTop: 1 } },
      problem: 'settings.schoolNameOnTop: Must be true or false, without quotes',
    },
    {
      fields: { settings: 1 },
      problem: 'settings: Must be settings in curly brackets, such as { "schoolNameOnTop": false }',
    },
    {
      fields: { price: '5.005' },
      problem: 'price: Must not have more than 2 decimals, like every amount in USD',
    },
    {
      fields: { price: '5', discount: '1.005' },
      problem: 'discount: Must not have more than 2 decimals, like every amount in USD',
    },
    { fields: { price: '5', discount: '5.01' }, problem: 'discount: Must not be larger than the price, which is 5' },
    {
      fields: { reverseCharge: true, taxRate: '0' },
      problem: 'taxRate: Must be left out with reverse charge, because the buyer pays the tax',
    },
  ])('says what is wrong with $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([problem]);
  });
});

describe('presentation', () => {
  it('prints amounts, dates and names as the original does', () => {
    expect(
      present({
        schoolName: 'Brightwater Art School',
        orderNumber: '20417',
        purchaseDate: '2027-03-09',
        productName: 'Pottery',
        productId: '20003',
        price: '1250',
        discountCode: 'WELCOME',
        discount: '0.50',
        taxRate: '20',
      }),
    ).toMatchObject({
      title: 'Receipt 20417',
      values: {
        topName: 'Brightwater Art School',
        numberLabel: 'Order Number',
        purchaseDate: '09 Mar 2027',
        issueDate: '',
        product: 'Pottery (ID: 20003)',
        price: '$1,250',
        totals: [
          { name: 'Discount (WELCOME)', value: '-$0.50' },
          { name: 'Subtotal', value: '$1,249.50' },
          { name: 'Tax (20.0%)', value: '$249.90' },
        ],
        total: '$1,499.40',
      },
    });
  });

  it('prints an empty receipt as zero', () => {
    expect(present({})).toMatchObject({
      title: 'Receipt',
      values: {
        product: '',
        price: '$0',
        totals: [
          { name: 'Subtotal', value: '$0' },
          { name: 'Tax', value: '$0' },
        ],
        total: '$0',
        hasCustomer: false,
        hasOrder: false,
      },
    });
  });

  it('follows the settings', () => {
    const settings = { numberLabel: 'Invoice Number', schoolNameOnTop: false };

    expect(present({ schoolName: 'Brightwater', settings })).toMatchObject({
      values: { topName: '', numberLabel: 'Invoice Number', schoolName: 'Brightwater' },
    });
  });

  it.each([
    { currency: 'EUR', price: '12.5', printed: '€12.50' },
    { currency: 'JPY', price: '8400', printed: '¥8,400' },
    { currency: 'KWD', price: '18.25', printed: 'KWD 18.250' },
    { currency: 'KWD', price: '18.000', printed: 'KWD 18' },
  ])('prints $price $currency as $printed', ({ currency, price, printed }) => {
    expect(present({ currency, price })).toMatchObject({ values: { price: printed } });
  });

  it('rounds the tax half away from zero, and keeps the decimals of its rate', () => {
    expect(present({ price: '0.50', discount: '0.20', taxRate: '8.25' })).toMatchObject({
      values: {
        totals: [{ name: 'Discount' }, {}, { name: 'Tax (8.25%)', value: '$0.02' }],
        total: '$0.32',
      },
    });
    expect(present({ price: '0.10', taxRate: '5' })).toMatchObject({ values: { total: '$0.11' } });
  });
});
