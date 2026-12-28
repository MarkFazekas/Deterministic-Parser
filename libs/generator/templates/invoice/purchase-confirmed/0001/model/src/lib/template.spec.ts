import { describe, expect, it } from 'vitest';

import { purchaseConfirmed0001 } from '../index';

const required = { template: 'invoice/purchase-confirmed/0001', currency: 'USD' };

function present(fields: object): unknown {
  return purchaseConfirmed0001.present(purchaseConfirmed0001.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = purchaseConfirmed0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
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
    { fields: { price: '5.005' }, problem: 'price: Must not have more than 2 decimals, like every amount in USD' },
    {
      fields: { price: '5', discount: '1.005' },
      problem: 'discount: Must not have more than 2 decimals, like every amount in USD',
    },
    { fields: { price: '5', discount: '5.01' }, problem: 'discount: Must not be larger than the price, which is 5' },
    { fields: { discountRate: '100.5' }, problem: 'discountRate: Must not be more than 100' },
    {
      fields: { price: '5', discount: '1', discountRate: '10' },
      problem: 'discountRate: Must be left out when the discount is given as an amount',
    },
  ])('says what is wrong with $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([problem]);
  });

  it('does not compare an invalid price', () => {
    expect(problems({ price: 'ten', discount: '5' })).toStrictEqual([expect.stringMatching(/^price: Must be a/)]);
  });
});

describe('presentation', () => {
  it('prints amounts, the date and the coupon as the original does', () => {
    const sale = {
      invoiceNumber: '20417',
      purchaseDate: '2027-03-09',
      price: '1250',
      couponCode: 'WELCOME',
      couponDuration: 'once',
      discount: '0.50',
      taxRate: '20',
    };

    expect(present(sale)).toMatchObject({
      title: 'Receipt 20417',
      values: {
        purchaseDate: 'Mar 9, 2027',
        price: '$1,250.00',
        totals: [
          { name: 'Subtotal', value: '$1,250.00' },
          { name: 'Coupon: WELCOME\n($0.50 USD off once)', value: '-$0.50' },
          { name: 'Sales tax (20.0%)', value: '$249.90' },
        ],
        total: '$1,499.40',
        amountPaid: '$1,499.40 USD',
      },
    });
  });

  it('prints an empty receipt as zero', () => {
    expect(present({})).toMatchObject({
      title: 'Receipt',
      values: {
        logo: '',
        productImage: '',
        purchaseDate: '',
        totals: [{ name: 'Subtotal', value: '$0.00' }],
        total: '$0.00',
      },
    });
  });

  it('prints a discount in percent, and leaves out an empty code and duration', () => {
    expect(present({ price: '64', discountRate: '12.50' })).toMatchObject({
      values: { totals: [{}, { name: 'Coupon\n(12.5% off)', value: '-$8.00' }], total: '$56.00' },
    });
  });

  it('prints a tax of zero only if it is given', () => {
    expect(present({ price: '64', taxRate: '0' })).toMatchObject({
      values: { totals: [{}, { name: 'Sales tax (0.0%)', value: '$0.00' }] },
    });
  });

  it.each([
    { currency: 'EUR', price: '12.5', printed: '€12.50', paid: '€12.50 EUR' },
    { currency: 'JPY', price: '8400', printed: '¥8,400', paid: '¥8,400 JPY' },
    { currency: 'KWD', price: '18.25', printed: 'KWD 18.250', paid: 'KWD 18.250' },
  ])('prints $price $currency as $printed', ({ currency, price, printed, paid }) => {
    expect(present({ currency, price })).toMatchObject({ values: { total: printed, amountPaid: paid } });
  });

  it('rounds the discount and the tax half away from zero', () => {
    expect(present({ price: '0.10', discountRate: '5', taxRate: '50' })).toMatchObject({
      values: { totals: [{}, { value: '-$0.01' }, { value: '$0.05' }], total: '$0.14' },
    });
  });
});
