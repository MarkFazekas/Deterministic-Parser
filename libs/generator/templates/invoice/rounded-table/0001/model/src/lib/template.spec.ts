import { describe, expect, it } from 'vitest';

import { roundedTable0001 } from '../index';

const required = { template: 'invoice/rounded-table/0001', currency: 'EUR' };
const credit = { settings: { invoiceKind: 'credit-invoice' } };

function present(fields: object): unknown {
  return roundedTable0001.present(roundedTable0001.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = roundedTable0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
  return issues.map(({ path, message }) => `${path.join('.')}: ${message}`);
}

describe('input', () => {
  it('needs only the template name and the currency', () => {
    expect(problems({})).toStrictEqual([]);
    expect(problems({ template: undefined, currency: undefined })).toStrictEqual([
      expect.stringMatching(/^template: /),
      'currency: Must be the code of an active currency, such as "EUR"',
    ]);
  });

  it.each([
    { fields: { items: {} }, problem: 'items: Must be a list of items in square brackets' },
    {
      fields: { items: ['Widget'] },
      problem: 'items.0: Must be an item in curly brackets, such as { "description": "Widget", "unitCost": "5" }',
    },
    {
      fields: { settings: 'credit' },
      problem: 'settings: Must be settings in curly brackets, such as { "invoiceKind": "credit-invoice" }',
    },
    {
      fields: { settings: { invoiceKind: 'credit' } },
      problem: 'settings.invoiceKind: Must be "invoice" or "credit-invoice"',
    },
    {
      fields: { items: [{}, { tax: '5' }] },
      problem: 'items.1.tax: Must be left out unless the setting invoiceKind is "credit-invoice"',
    },
    {
      fields: { originalInvoiceNumber: 'BW-270398' },
      problem: 'originalInvoiceNumber: Must be left out unless the setting invoiceKind is "credit-invoice"',
    },
  ])('says what is wrong with $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([problem]);
  });

  it('accepts the fields of a credit invoice only there', () => {
    expect(problems({ ...credit, originalInvoiceNumber: 'BW-270398', items: [{ tax: '5' }] })).toStrictEqual([]);
  });
});

describe('presentation', () => {
  it('prints rows, totals and dates as the original does', () => {
    const sale = {
      sellerName: 'Brightwater Garden Goods',
      invoiceNumber: 'BW-270417',
      issueDate: '2027-03-09',
      orderDate: '2027-11-23',
      items: [{ description: 'Oak bench', quantity: '2.50', unitCost: '1040' }, { description: 'Twine' }],
      shipping: '18.5',
      taxRate: '8.250',
    };

    expect(present(sale)).toMatchObject({
      title: 'Brightwater Garden Goods: Invoice BW-270417',
      values: {
        heading: 'Invoice',
        isCredit: false,
        issueDate: 'March 9 2027',
        orderDate: 'November 23 2027',
        rows: [
          { description: 'Oak bench', quantity: '2.5', amounts: [['€1.040.00'], ['€214.50'], ['€2.814.50']] },
          { description: 'Twine', quantity: '1', amounts: [['€0'], ['€0'], ['€0']] },
          { description: 'Shipping & packaging', quantity: '1', amounts: [['€18.50'], ['€1.53'], ['€20.03']] },
        ],
        net: '€2.618.50',
        taxRate: '8.25%',
        tax: '€216.03',
        total: '€2.834.53',
      },
    });
  });

  it('prints an empty invoice without rows', () => {
    expect(present({})).toMatchObject({
      title: 'Invoice',
      values: { logo: '', issueDate: '', orderDate: '', rows: [], net: '€0', taxRate: '0%', tax: '€0', total: '€0' },
    });
  });

  it.each([
    { currency: 'EUR', tax: '€ 0' },
    { currency: 'KWD', tax: 'KWD 0' },
  ])('has a space in the $currency tax of nothing for the shipping', ({ currency, tax }) => {
    expect(present({ currency, shipping: '14' })).toMatchObject({ values: { rows: [{ amounts: [{}, [tax], {}] }] } });
  });

  it('keeps a tax that only ends with zero', () => {
    expect(present({ shipping: '14', taxRate: '50' })).toMatchObject({
      values: { rows: [{ amounts: [['€14.00'], ['€7.00'], ['€21.00']] }] },
    });
  });

  it('turns the sign of a credit invoice, and takes its tax at the end from the total', () => {
    const items = [{ unitCost: '40', tax: '80' }, { unitCost: '60' }];

    expect(present({ ...credit, items, taxRate: '20', invoiceNumber: 'BW-270431' })).toMatchObject({
      title: 'Credit invoice BW-270431',
      values: {
        isCredit: true,
        rows: [
          {
            amounts: [
              ['€-', '40.00'],
              ['€-', '80.00'],
              ['€-', '120.00'],
            ],
          },
          {
            amounts: [
              ['€-', '60.00'],
              ['€-', '12.00'],
              ['€-', '72.00'],
            ],
          },
        ],
        net: '€-160.00',
        tax: '€-32.00',
        total: '€-192.00',
      },
    });
  });

  it('adds exact amounts, and rounds only for printing', () => {
    const items = [{ unitCost: '10.004' }, { unitCost: '10.004' }];

    expect(present({ items })).toMatchObject({
      values: { rows: [{ amounts: [['€10.00'], ['€0'], ['€10.00']] }, {}], total: '€20.01' },
    });
  });

  it.each([
    { currency: 'USD', unitCost: '12.5', printed: '$12.50' },
    { currency: 'JPY', unitCost: '8400', printed: '¥8.400' },
    { currency: 'KWD', unitCost: '1018.25', printed: 'KWD 1.018.250' },
    { currency: 'EUR', unitCost: '1234567.8', printed: '€1.234.567.80' },
  ])('prints $unitCost $currency as $printed', ({ currency, unitCost, printed }) => {
    expect(present({ currency, items: [{ unitCost }] })).toMatchObject({ values: { total: printed } });
  });
});
