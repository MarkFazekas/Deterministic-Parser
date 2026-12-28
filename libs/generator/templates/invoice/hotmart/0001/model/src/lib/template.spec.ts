import { describe, expect, it } from 'vitest';

import { hotmart0001 } from '../index';

const required = { template: 'invoice/hotmart/0001', currency: 'EUR' };

function present(fields: object): unknown {
  return hotmart0001.present(hotmart0001.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = hotmart0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
  return issues.map(({ path, message }) => `${path.join('.')}: ${message}`);
}

describe('input', () => {
  it('needs only the template name and the currency', () => {
    expect(problems({})).toStrictEqual([]);
    expect(problems({ template: undefined, currency: undefined })).toStrictEqual([
      expect.stringMatching(/^template: /),
      'currency: Must be the code of a supported currency, such as "EUR"',
    ]);
  });

  it.each([
    {
      fields: { purchaseDate: '27/12/2026' },
      problem: 'purchaseDate: Must be an existing date in the form "2026-12-27"',
    },
    { fields: { taxNote: null }, problem: 'taxNote: Must be text in quotes' },
    { fields: { items: {} }, problem: 'items: Must be a list of items in square brackets' },
    {
      fields: { items: ['Widget'] },
      problem: 'items.0: Must be an item in curly brackets, such as { "description": "Widget", "unitCost": "5" }',
    },
    {
      fields: { settings: 1 },
      problem: 'settings: Must be settings in curly brackets, such as { "rounding": "at-end" }',
    },
    { fields: { settings: { rounding: 'never' } }, problem: 'settings.rounding: Must be "per-line" or "at-end"' },
    {
      fields: { settings: { dateFormat: 'MM/DD/YYYY' } },
      problem: 'settings.dateFormat: Must be "DD/MM/YYYY", "YYYY-MM-DD" or "DD MMM YYYY"',
    },
  ])('says what belongs in $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([problem]);
  });

  it('rejects a discount, which the original does not have', () => {
    expect(problems({ discount: '1' })).toHaveLength(1);
  });

  it.each([
    { currency: 'JPY', accepted: '5.00', rejected: '5.5', decimals: 0 },
    { currency: 'EUR', accepted: '5.550', rejected: '5.555', decimals: 2 },
    { currency: 'KWD', accepted: '5.555', rejected: '5.5555', decimals: 3 },
  ])('rejects an installment fee of $rejected in $currency', ({ currency, accepted, rejected, decimals }) => {
    expect(problems({ currency, installmentFee: accepted })).toStrictEqual([]);
    expect(problems({ currency, installmentFee: rejected })).toStrictEqual([
      `installmentFee: Must not have more than ${String(decimals)} decimals, like every amount in ${currency}`,
    ]);
  });

  it('does not compare an invalid fee', () => {
    expect(problems({ installmentFee: 'ten' })).toStrictEqual([expect.stringMatching(/^installmentFee: Must be a/)]);
  });
});

describe('presentation', () => {
  it('prints an invoice as the original does', () => {
    const sale = {
      invoiceNumber: 'INV-1',
      purchaseDate: '2027-01-05',
      issueDate: '2027-03-14',
      items: [
        { description: 'Course\nOnline lessons', unitCost: '1250', quantity: '2.0' },
        { unitCost: '10.5550', quantity: '1.5' },
      ],
      taxRate: '8.250',
      installmentFee: '3.5',
    };

    expect(present(sale)).toMatchObject({
      title: 'Invoice INV-1',
      values: {
        logo: '',
        purchaseDate: '05/01/2027',
        issueDate: '14/03/2027',
        items: [
          { description: 'Course\nOnline lessons', unitCost: '€ 1,250.00', quantity: '2', amount: '€ 2,500.00' },
          { description: '', unitCost: '€ 10.555', quantity: '1.5', amount: '€ 15.83' },
        ],
        subtotal: '€ 2,515.83',
        taxRate: '8.25%',
        tax: '€ 207.56',
        installmentFee: '€ 3.50',
        total: '€ 2,726.89',
      },
    });
  });

  it('prints an empty invoice as zero, without dates', () => {
    const zero = '€ 0.00';

    expect(present({})).toMatchObject({
      title: 'Invoice',
      values: {
        purchaseDate: '',
        issueDate: '',
        items: [],
        subtotal: zero,
        taxRate: '0.00%',
        tax: zero,
        installmentFee: zero,
        total: zero,
      },
    });
  });

  it.each([
    { taxRate: '23', printed: '23.00%' },
    { taxRate: '5.125', printed: '5.125%' },
  ])('prints a tax rate of $taxRate with two decimals or more', ({ taxRate, printed }) => {
    expect(present({ taxRate })).toMatchObject({ values: { taxRate: printed } });
  });

  it.each([
    { currency: 'JPY', unitCost: '¥ 1,234.5', total: '¥ 1,235' },
    { currency: 'CHF', unitCost: 'CHF 1,234.50', total: 'CHF 1,234.50' },
    { currency: 'KWD', unitCost: 'KWD 1,234.500', total: 'KWD 1,234.500' },
  ])('prints $total with the decimals of the currency', ({ currency, unitCost, total }) => {
    expect(present({ currency, items: [{ unitCost: '1234.5', quantity: '1' }] })).toMatchObject({
      values: { items: [{ unitCost, amount: total }], total },
    });
  });

  it.each([
    { dateFormat: 'YYYY-MM-DD', issueDate: '2027-01-05' },
    { dateFormat: 'DD MMM YYYY', issueDate: '05 Jan 2027' },
  ])('$dateFormat prints $issueDate', ({ dateFormat, issueDate }) => {
    const dates = { issueDate: '2027-01-05', purchaseDate: '2027-01-05' };

    expect(present({ ...dates, settings: { dateFormat } })).toMatchObject({
      values: { issueDate, purchaseDate: issueDate },
    });
  });
});

it.each([
  { rounding: undefined, total: '€ 34.84' },
  { rounding: 'per-line', total: '€ 34.84' },
  { rounding: 'at-end', total: '€ 34.83' },
])('rounding $rounding gives $total', ({ rounding, total }) => {
  const items = [{ unitCost: '10.555', quantity: '3' }];

  expect(present({ items, taxRate: '10', settings: { rounding } })).toMatchObject({
    values: { items: [{ amount: '€ 31.67' }], subtotal: '€ 31.67', tax: '€ 3.17', total },
  });
});
