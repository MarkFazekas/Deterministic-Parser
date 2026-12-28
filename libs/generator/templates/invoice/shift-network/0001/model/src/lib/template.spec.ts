import { describe, expect, it } from 'vitest';

import { shiftNetwork0001 } from '../index';

const required = { template: 'invoice/shift-network/0001', currency: 'USD' };

function present(fields: object): unknown {
  return shiftNetwork0001.present(shiftNetwork0001.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = shiftNetwork0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
  return issues.map(({ path, message }) => `${path.join('.')}: ${message}`);
}

describe('input', () => {
  it('needs only the template name and the currency', () => {
    expect(problems({})).toStrictEqual([]);
    expect(problems({ template: undefined, currency: undefined })).toStrictEqual([
      expect.stringMatching(/^template: /),
      'currency: Must be the code of a supported currency, such as "USD"',
    ]);
  });

  it.each([
    { fields: { dueDate: '03/09/2027' }, problem: 'dueDate: Must be an existing date in the form "2026-12-27"' },
    { fields: { clientName: null }, problem: 'clientName: Must be text in quotes' },
    { fields: { items: {} }, problem: 'items: Must be a list of items in square brackets' },
    {
      fields: { items: ['Widget'] },
      problem: 'items.0: Must be an item in curly brackets, such as { "description": "Widget", "unitCost": "5" }',
    },
    { fields: { payments: {} }, problem: 'payments: Must be a list of payments in square brackets' },
    {
      fields: { payments: ['5'] },
      problem:
        'payments.0: Must be a payment in curly brackets, such as { "method": "Credit Card - Approved", "amount": "5" }',
    },
    {
      fields: { settings: 1 },
      problem: 'settings: Must be settings in curly brackets, such as { "rounding": "at-end" }',
    },
    { fields: { settings: { rounding: 'never' } }, problem: 'settings.rounding: Must be "per-line" or "at-end"' },
  ])('says what belongs in $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([problem]);
  });

  it.each([
    { unitCost: 5, message: 'Must be a decimal number in quotes, such as "1249.50"' },
    { unitCost: '+5', message: 'Must be a number such as 1249.50 or -1249.50, without thousands separator' },
    { unitCost: '1,249', message: 'Must be a number such as 1249.50 or -1249.50, without thousands separator' },
    { unitCost: '-1234567890123', message: 'Must have at most 12 digits before the point and 6 after it' },
    { unitCost: '0.1234567', message: 'Must have at most 12 digits before the point and 6 after it' },
  ])('rejects the price $unitCost', ({ unitCost, message }) => {
    expect(problems({ items: [{ unitCost }] })).toStrictEqual([`items.0.unitCost: ${message}`]);
  });

  it.each([
    { currency: 'JPY', accepted: '5.00', rejected: '-5.5', decimals: 0 },
    { currency: 'KWD', accepted: '-5.555', rejected: '5.5555', decimals: 3 },
  ])('rejects a payment of $rejected in $currency', ({ currency, accepted, rejected, decimals }) => {
    expect(problems({ currency, payments: [{ amount: accepted }, { amount: rejected }] })).toStrictEqual([
      `payments.1.amount: Must not have more than ${String(decimals)} decimals, like every amount in ${currency}`,
    ]);
  });

  it('does not count the decimals of an invalid number', () => {
    expect(problems({ payments: [{ amount: 'ten' }] })).toStrictEqual([
      expect.stringMatching(/^payments\.0\.amount: Must be a number/),
    ]);
  });
});

describe('presentation', () => {
  it('prints an invoice as the original does', () => {
    const invoice = {
      invoiceNumber: '88104',
      issueDate: '2027-03-09',
      dueDate: '2027-04-10',
      items: [
        { productNumber: 'PAINT01', description: 'Five modules.', unitCost: '1235', quantity: '2.0' },
        { productNumber: 'SPRING 20% Off', unitCost: '-47', quantity: '1' },
      ],
      payments: [
        { date: '2027-03-09', method: 'Credit Card - Approved', amount: '1400' },
        { date: '2027-10-05', method: 'Refund', amount: '-21.25' },
      ],
    };

    expect(present(invoice)).toMatchObject({
      title: 'Invoice 88104',
      values: {
        issueDate: 'March 9, 2027',
        dueDate: '04/10/2027',
        dueDateInTable: '4/10/2027',
        items: [
          { text: 'PAINT01 - $1,235.00 - Five modules.', unitCost: '$1,235.00', quantity: '2', amount: '$2,470.00' },
          { text: 'SPRING 20% Off - -$47.00', unitCost: '-$47.00', quantity: '1', amount: '-$47.00' },
        ],
        purchases: '$2,423.00',
        payments: [
          { date: '3/9/2027', method: 'Credit Card - Approved', amount: '$1,400.00' },
          { date: '10/5/2027', method: 'Refund', amount: '-$21.25' },
        ],
        paid: '$1,378.75',
        outstanding: '$1,044.25',
      },
    });
  });

  it('prints an empty invoice as zero without dates', () => {
    expect(present({})).toMatchObject({
      title: 'Invoice',
      values: {
        logo: '',
        issueDate: '',
        dueDate: '',
        dueDateInTable: '',
        items: [],
        purchases: '$0.00',
        payments: [],
        paid: '$0.00',
        outstanding: '$0.00',
      },
    });
  });

  it.each([
    { item: { description: 'Brush set', unitCost: '5' }, text: 'Brush set' },
    { item: { productNumber: ' ', description: 'Brush set' }, text: 'Brush set' },
    { item: { productNumber: 'BRUSH' }, text: 'BRUSH - $0.00' },
    { item: {}, text: '' },
  ])('describes $item as "$text"', ({ item, text }) => {
    expect(present({ items: [item] })).toMatchObject({ values: { items: [{ text }] } });
  });

  it('prints a negative balance after a payment of too much', () => {
    expect(present({ payments: [{ amount: '5' }] })).toMatchObject({ values: { outstanding: '-$5.00' } });
  });

  it.each([
    { currency: 'JPY', unitCost: '¥1,234.5', total: '¥1,235' },
    { currency: 'EUR', unitCost: '€1,234.50', total: '€1,234.50' },
    { currency: 'KWD', unitCost: 'KWD 1,234.500', total: 'KWD 1,234.500' },
  ])('prints $total with the decimals and the sign of the currency', ({ currency, unitCost, total }) => {
    expect(present({ currency, items: [{ unitCost: '1234.5', quantity: '1' }] })).toMatchObject({
      values: { items: [{ unitCost, amount: total }], purchases: total },
    });
  });

  it('prints no minus before an amount that rounds to zero', () => {
    const items = [{ unitCost: '-0.004', quantity: '1' }];

    expect(present({ items, settings: { rounding: 'at-end' } })).toMatchObject({
      values: { items: [{ unitCost: '-$0.004', amount: '$0.00' }], purchases: '$0.00' },
    });
  });
});

describe('rounding', () => {
  const items = [
    { unitCost: '10.555', quantity: '1' },
    { unitCost: '10.555', quantity: '1' },
  ];

  it.each([
    { rounding: undefined, purchases: '$21.12', outstanding: '$0.01' },
    { rounding: 'per-line', purchases: '$21.12', outstanding: '$0.01' },
    { rounding: 'at-end', purchases: '$21.11', outstanding: '$0.00' },
  ])('$rounding gives $purchases', ({ rounding, purchases, outstanding }) => {
    expect(present({ items, payments: [{ amount: '21.11' }], settings: { rounding } })).toMatchObject({
      values: { items: [{ amount: '$10.56' }, { amount: '$10.56' }], purchases, outstanding },
    });
  });

  it('takes the payments off the sum as it is printed', () => {
    const [item] = items;

    expect(present({ items: [item], payments: [{ amount: '10.56' }], settings: { rounding: 'at-end' } })).toMatchObject(
      { values: { purchases: '$10.56', outstanding: '$0.00' } },
    );
  });
});
