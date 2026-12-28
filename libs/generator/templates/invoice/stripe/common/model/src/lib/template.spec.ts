import { describe, expect, it } from 'vitest';

import { makeTemplate } from '../index';

const template = makeTemplate({
  version: '0001',
  period: 'now',
  measures: '',
  hasPaymentHistory: false,
  isAmountAsWideAsTotal: false,
});

const required = { template: 'invoice/stripe/0001', currency: 'USD' };

function present(fields: object): unknown {
  return template.present(template.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = template.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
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
    { fields: { accentColor: 'red' }, problem: 'accentColor: Must be a colour such as "#525f7f"' },
    { fields: { accentColor: '#fff"/>' }, problem: 'accentColor: Must be a colour such as "#525f7f"' },
    { fields: { invoiceNumber: 'W'.repeat(101) }, problem: 'invoiceNumber: Must have at most 100 characters' },
    { fields: { sellerName: '\0' }, problem: 'sellerName: Must not contain control characters or broken Unicode' },
    { fields: { reverseCharge: 'yes' }, problem: 'reverseCharge: Must be true or false, without quotes' },
    { fields: { settings: { payOnline: 1 } }, problem: 'settings.payOnline: Must be true or false, without quotes' },
    { fields: { settings: { rounding: 'none' } }, problem: 'settings.rounding: Must be "per-line" or "at-end"' },
    {
      fields: { settings: 1 },
      problem: 'settings: Must be settings in curly brackets, such as { "payOnline": false }',
    },
    { fields: { customFields: {} }, problem: 'customFields: Must be a list of fields in square brackets' },
    { fields: { sellerTaxIds: {} }, problem: 'sellerTaxIds: Must be a list of tax numbers in square brackets' },
    {
      fields: { clientTaxIds: ['1'] },
      problem:
        'clientTaxIds.0: Must be a name and a value in curly brackets, such as { "name": "VAT", "value": "XX00000000" }',
    },
    { fields: { items: {} }, problem: 'items: Must be a list of items in square brackets' },
    {
      fields: { items: ['Widget'] },
      problem: 'items.0: Must be an item in curly brackets, such as { "description": "Widget", "unitCost": "5" }',
    },
    {
      fields: { items: [{ unitCost: 5 }] },
      problem: 'items.0.unitCost: Must be a decimal number in quotes, such as "1249.50"',
    },
    {
      fields: { items: [{ unitCost: '1,000' }] },
      problem:
        'items.0.unitCost: Must be a number such as 1249.50, or -1249.50 for a credit, without thousands separator',
    },
    {
      fields: { items: [{ unitCost: '1.0000001' }] },
      problem: 'items.0.unitCost: Must have at most 12 digits before the point and 6 after it',
    },
  ])('says what belongs in $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([problem]);
  });

  it('allows a discount up to the printed subtotal, with the decimals of the currency', () => {
    const items = [{ unitCost: '10.555', quantity: '3' }];

    expect(problems({ items, discount: '31.67' })).toStrictEqual([]);
    expect(problems({ items, discount: '31.68' })).toStrictEqual([
      'discount: Must not be larger than the subtotal, which is 31.67',
    ]);
    expect(problems({ items, discount: '5.555' })).toStrictEqual([
      'discount: Must not have more than 2 decimals, like every amount in USD',
    ]);
  });

  it('allows credits up to the other items', () => {
    const items = [{ unitCost: '10', quantity: '1' }];

    expect(problems({ items: [...items, { unitCost: '-10', quantity: '1' }] })).toStrictEqual([]);
    expect(problems({ items: [...items, { unitCost: '-10.01', quantity: '1' }] })).toStrictEqual([
      'items.1.unitCost: Must not make the credits larger than the other items together',
    ]);
  });

  it('has either a tax rate or reverse charge', () => {
    expect(problems({ reverseCharge: true, taxRate: '0' })).toStrictEqual([
      'taxRate: Must be left out with reverse charge, because the buyer pays the tax',
    ]);
  });
});

describe('presentation', () => {
  it('prints amounts and dates as the original does', () => {
    expect(
      present({
        invoiceNumber: '0001-22',
        issueDate: '2027-03-09',
        dueDate: '2027-03-24',
        customFields: [{ name: 'Project', value: 'Harbour' }],
        items: [
          { description: 'Plan', unitCost: '1249.99', quantity: '3.0' },
          { description: 'Unused time', unitCost: '-3.6', quantity: '1' },
          { unitCost: '0.0045', quantity: '1000' },
        ],
      }),
    ).toMatchObject({
      title: 'Invoice 0001-22',
      values: {
        accentColor: '#525f7f',
        details: [
          { name: 'Invoice number', value: '0001-22' },
          { name: 'Date of issue', value: 'March 9, 2027' },
          { name: 'Date due', value: 'March 24, 2027' },
          { name: 'Project', value: 'Harbour' },
        ],
        due: '$3,750.87 USD due March 24, 2027',
        reference: '0001-22 · $3,750.87 USD due March 24, 2027',
        items: [
          { description: 'Plan', unitCost: '$1,249.99', quantity: '3', amount: '$3,749.97' },
          { description: 'Unused time', unitCost: '', quantity: '1', amount: '-$3.60' },
          { description: '', unitCost: '$0.0045', quantity: '1,000', amount: '$4.50' },
        ],
        totals: [
          { name: 'Subtotal', value: '$3,750.87' },
          { name: 'Total', value: '$3,750.87' },
        ],
        total: '$3,750.87',
        amountDue: '$3,750.87 USD',
        bankAccount: [],
      },
    });
  });

  it('prints an empty invoice as zero', () => {
    expect(present({})).toMatchObject({
      title: 'Invoice',
      values: { details: [], due: '$0.00 USD due', reference: '$0.00 USD due', items: [], amountDue: '$0.00 USD' },
    });
  });

  it('prints the line at the bottom only if it is wanted', () => {
    expect(present({ settings: { footerReference: false } })).toMatchObject({ values: { reference: '' } });
  });

  it.each([
    { currency: 'EUR', amount: '€1,234.50', due: '€1,234.50' },
    { currency: 'SGD', amount: 'S$1,234.50', due: 'S$1,234.50' },
    { currency: 'HUF', amount: '1,234.50Ft', due: '1,234.50Ft' },
    { currency: 'JPY', amount: '¥1,235', due: '¥1,235' },
    { currency: 'KWD', amount: 'KWD 1,234.500', due: 'KWD 1,234.500' },
    { currency: 'USD', amount: '$1,234.50', due: '$1,234.50 USD' },
  ])('prints $due', ({ currency, amount, due }) => {
    expect(present({ currency, items: [{ unitCost: '1234.5', quantity: '1' }] })).toMatchObject({
      values: { items: [{ amount }], amountDue: due },
    });
  });

  it('prints no minus before a credit that rounds to zero', () => {
    const items = [{ unitCost: '-0.001', quantity: '1' }];

    expect(present({ items, settings: { rounding: 'at-end' } })).toMatchObject({
      values: { items: [{ amount: '$0.00' }] },
    });
  });

  it('names the discount and the tax, also a tax of zero', () => {
    const items = [{ unitCost: '50', quantity: '1' }];

    expect(present({ items, discount: '5', taxRate: '0' })).toMatchObject({
      values: {
        totals: [
          { name: 'Subtotal', value: '$50.00' },
          { name: 'Discount ($5.00 off)', value: '-$5.00' },
          { name: 'Total excluding tax', value: '$45.00' },
          { name: 'Tax (0% on $45.00)', value: '$0.00' },
          { name: 'Total', value: '$45.00' },
        ],
      },
    });
    expect(present({ items, discount: '5', discountName: 'WELCOME', taxRate: '8.250', taxName: 'VAT' })).toMatchObject({
      values: {
        totals: [
          {},
          { name: 'WELCOME ($5.00 off)' },
          {},
          { name: 'VAT (8.25% on $45.00)', value: '$3.71' },
          { value: '$48.71' },
        ],
      },
    });
  });

  it('adds the invoice number to a bank account as its reference', () => {
    expect(present({ invoiceNumber: '22', bankName: 'Example Bank', accountNumber: ' ' })).toMatchObject({
      values: {
        bankAccount: [
          { name: 'Bank name', value: 'Example Bank' },
          { name: 'Reference', value: '22' },
        ],
      },
    });
  });

  it('moves the note about reverse charge into the totals', () => {
    const items = [{ unitCost: '40', quantity: '1' }];

    expect(present({ items, reverseCharge: true })).toMatchObject({ values: { hasTaxColumn: true, totals: [{}, {}] } });
    expect(present({ items, reverseCharge: true, settings: { reverseChargeNote: 'totals' } })).toMatchObject({
      values: {
        hasTaxColumn: false,
        totals: [
          { name: 'Subtotal' },
          { name: 'Tax to be paid on reverse charge basis', value: '' },
          { name: 'Total' },
        ],
      },
    });
  });

  it('explains ACH without a reference', () => {
    const settings = { bankInstructions: 'ach' };

    expect(present({ settings, invoiceNumber: '22', bankName: 'Example Bank' })).toMatchObject({
      values: { isAch: true, bankAccount: [{ name: 'Bank name', value: 'Example Bank' }] },
    });
  });
});

describe('a receipt', () => {
  const receipt = {
    settings: { kind: 'receipt' },
    invoiceNumber: '0009-22',
    receiptNumber: '0000-0014',
    issueDate: '2027-03-09',
    dueDate: '2027-03-24',
    paidDate: '2027-03-12',
    paymentMethod: 'Visa - 0000',
    closingNote: 'Goodbye.',
    items: [{ unitCost: '40', quantity: '1' }],
  };

  it('prints the payment instead of what is due', () => {
    expect(present(receipt)).toMatchObject({
      title: 'Receipt 0000-0014',
      values: {
        heading: 'Receipt',
        details: [
          { name: 'Invoice number', value: '0009-22' },
          { name: 'Receipt number', value: '0000-0014' },
          { name: 'Date paid', value: 'March 12, 2027' },
          { name: 'Payment method', value: 'Visa - 0000' },
        ],
        due: '$40.00 paid on March 12, 2027',
        reference: '0000-0014 · $40.00 paid on March 12, 2027',
        payOnline: false,
        totalLabel: 'Amount paid',
        amountDue: '$40.00',
        hasPaymentHistory: false,
        closingNote: 'Goodbye.',
      },
    });
  });

  it('has the payment method in the table of a version with one', () => {
    const newer = makeTemplate({
      version: '0001',
      period: 'now',
      measures: '',
      hasPaymentHistory: true,
      isAmountAsWideAsTotal: false,
    });
    const { values } = newer.present(newer.inputSchema.parse({ ...required, ...receipt }));

    expect(values).toMatchObject({ hasPaymentHistory: true, details: [{}, {}, { name: 'Date paid' }] });
  });

  it('needs no date', () => {
    expect(present({ settings: { kind: 'receipt' } })).toMatchObject({
      title: 'Receipt',
      values: { due: '$0.00 paid' },
    });
  });

  it('leaves its fields out of an invoice', () => {
    expect(present({ ...receipt, settings: {} })).toMatchObject({
      values: { heading: 'Invoice', closingNote: '', details: [{}, { name: 'Date of issue' }, { name: 'Date due' }] },
    });
  });
});

describe('rounding', () => {
  const checkValues = { items: [{ unitCost: '10.555', quantity: '3' }], discount: '5', taxRate: '10' };

  it.each([
    { rounding: undefined, amountDue: '$29.34 USD' },
    { rounding: 'per-line', amountDue: '$29.34 USD' },
    { rounding: 'at-end', amountDue: '$29.33 USD' },
  ])('$rounding gives $amountDue', ({ rounding, amountDue }) => {
    expect(present({ ...checkValues, settings: { rounding } })).toMatchObject({ values: { amountDue } });
  });

  it('at-end never makes a negative total of a full discount', () => {
    expect(present({ ...checkValues, discount: '31.67', settings: { rounding: 'at-end' } })).toMatchObject({
      values: { amountDue: '$0.00 USD' },
    });
  });
});
