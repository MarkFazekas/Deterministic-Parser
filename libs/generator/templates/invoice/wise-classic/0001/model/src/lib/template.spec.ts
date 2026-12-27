import { describe, expect, it, vi } from 'vitest';

import { wiseClassic0001 } from '../index';

const required = { template: 'invoice/wise-classic/0001', currency: 'USD' };

function present(fields: object): unknown {
  return wiseClassic0001.present(wiseClassic0001.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = wiseClassic0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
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

  it.each(['discount', 'taxRate'])('takes only a decimal number as %s', (field) => {
    expect(problems({ items: [{ unitCost: '1', quantity: '1' }], [field]: '0.5' })).toStrictEqual([]);
    expect(problems({ [field]: '-1' })).toStrictEqual([expect.stringMatching(`^${field}: Must be a number`)]);
    expect(problems({ [field]: 1 })).toStrictEqual([expect.stringMatching(`^${field}: Must be a decimal number`)]);
  });

  it.each([
    { fields: { issueDate: '12/27/2026' }, problem: 'issueDate: Must be an existing date in the form "2026-12-27"' },
    { fields: { terms: null }, problem: 'terms: Must be text in quotes' },
    { fields: { sellerName: '\0' }, problem: 'sellerName: Must not contain control characters or broken Unicode' },
    { fields: { items: {} }, problem: 'items: Must be a list of items in square brackets' },
    {
      fields: { items: ['Widget'] },
      problem: 'items.0: Must be an item in curly brackets, such as { "description": "Widget", "unitCost": "5" }',
    },
    { fields: { settings: 1 }, problem: 'settings: Must be settings in curly brackets, such as { "banner": true }' },
    {
      fields: { settings: { rounding: 'match-wise' } },
      problem: 'settings.rounding: Must be "per-line" or "at-end"',
    },
    {
      fields: { settings: { dateFormat: 'DD/MM/YYYY' } },
      problem: 'settings.dateFormat: Must be "MM/DD/YYYY", "YYYY-MM-DD" or "DD MMM YYYY"',
    },
    { fields: { settings: { banner: 'yes' } }, problem: 'settings.banner: Must be true or false, without quotes' },
  ])('says what belongs in $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([problem]);
  });

  it.each(['shipping', 'dueDate', 'purchaseOrder'])('rejects %s, which only Wise Web has', (field) => {
    expect(problems({ [field]: '1' })).toHaveLength(1);
  });

  it('allows a discount up to the printed subtotal', () => {
    const items = [{ unitCost: '10.555', quantity: '3' }];

    expect(problems({ items, discount: '31.67' })).toStrictEqual([]);
    expect(problems({ items, discount: '31.68' })).toStrictEqual([
      'discount: Must not be larger than the subtotal, which is 31.67',
    ]);
  });

  it.each([
    { currency: 'JPY', accepted: '5.00', rejected: '5.5', decimals: 0 },
    { currency: 'USD', accepted: '5.550', rejected: '5.555', decimals: 2 },
    { currency: 'KWD', accepted: '5.555', rejected: '5.5555', decimals: 3 },
  ])('rejects a discount of $rejected in $currency', ({ currency, accepted, rejected, decimals }) => {
    const document = { currency, items: [{ unitCost: '10', quantity: '1' }] };

    expect(problems({ ...document, discount: accepted })).toStrictEqual([]);
    expect(problems({ ...document, discount: rejected })).toStrictEqual([
      `discount: Must not have more than ${String(decimals)} decimals, like every amount in ${currency}`,
    ]);
  });

  it('does not calculate with invalid numbers', () => {
    expect(problems({ items: [{ unitCost: 'ten' }], discount: '5' })).toStrictEqual([
      expect.stringMatching(/^items\.0\.unitCost: /),
    ]);
  });
});

describe('presentation', () => {
  it('prints numbers and the date as the original does', () => {
    expect(
      present({
        invoiceNumber: '00001',
        issueDate: '2026-12-27',
        items: [
          { description: 'Widget', unitCost: '12.5', quantity: '40.0' },
          { unitCost: '1249.99', quantity: '3' },
          { unitCost: '10.5550', quantity: '1.5' },
        ],
        discount: '50',
        taxRate: '8.250',
      }),
    ).toMatchObject({
      title: 'Invoice 00001',
      values: {
        issueDate: '12/27/2026',
        items: [
          { description: 'Widget', unitCost: '$12.50', quantity: '40', amount: '$500.00' },
          { description: '', unitCost: '$1,249.99', quantity: '3', amount: '$3,749.97' },
          { description: '', unitCost: '$10.555', quantity: '1.5', amount: '$15.83' },
        ],
        subtotal: '$4,265.80',
        discount: '-$50.00',
        taxRate: '8.25%',
        tax: '$347.80',
        total: '$4,563.60',
      },
    });
  });

  it('prints an invoice without items as zero, and no discount', () => {
    expect(present({})).toMatchObject({
      title: 'Invoice',
      values: {
        issueDate: '',
        items: [],
        subtotal: '$0.00',
        discount: '',
        taxRate: '0%',
        tax: '$0.00',
        total: '$0.00',
      },
    });
  });

  it('counts and prints a missing number of an item as zero', () => {
    expect(present({ items: [{}, { unitCost: '5' }] })).toMatchObject({
      values: {
        items: [
          { unitCost: '$0.00', quantity: '0', amount: '$0.00' },
          { unitCost: '$5.00', quantity: '0', amount: '$0.00' },
        ],
      },
    });
  });

  it.each([
    { currency: 'JPY', unitCost: '¥1,234.5', discount: '-¥10', total: '¥1,225' },
    { currency: 'EUR', unitCost: '€1,234.50', discount: '-€10.00', total: '€1,224.50' },
    { currency: 'CHF', unitCost: 'CHF 1,234.50', discount: '-CHF 10.00', total: 'CHF 1,224.50' },
    { currency: 'KWD', unitCost: 'KWD 1,234.500', discount: '-KWD 10.000', total: 'KWD 1,224.500' },
  ])('prints $total with the sign or the code in front', ({ currency, unitCost, ...totals }) => {
    const items = [{ unitCost: '1234.5', quantity: '1' }];

    expect(present({ currency, items, discount: '10' })).toMatchObject({
      values: { items: [{ unitCost }], ...totals },
    });
  });

  it.each([
    { dateFormat: undefined, issueDate: '01/05/2027' },
    { dateFormat: 'MM/DD/YYYY', issueDate: '01/05/2027' },
    { dateFormat: 'YYYY-MM-DD', issueDate: '2027-01-05' },
    { dateFormat: 'DD MMM YYYY', issueDate: '05 Jan 2027' },
  ])('$dateFormat prints $issueDate', ({ dateFormat, issueDate }) => {
    expect(present({ issueDate: '2027-01-05', settings: { dateFormat } })).toMatchObject({ values: { issueDate } });
  });
});

describe('rounding', () => {
  const checkValues = { items: [{ unitCost: '10.555', quantity: '3' }], discount: '5', taxRate: '10' };

  it.each([
    { rounding: undefined, total: '$29.34' },
    { rounding: 'per-line', total: '$29.34' },
    { rounding: 'at-end', total: '$29.33' },
  ])('$rounding gives $total', ({ rounding, total }) => {
    expect(present({ ...checkValues, settings: { rounding } })).toMatchObject({
      values: { items: [{ amount: '$31.67' }], subtotal: '$31.67', tax: '$2.67', total },
    });
  });

  it.each([
    { rounding: 'at-end', subtotal: '$0.01' },
    { rounding: 'per-line', subtotal: '$0.00' },
  ])('$rounding makes $subtotal of three lines of 0.004', ({ rounding, subtotal }) => {
    const line = { unitCost: '0.004', quantity: '1' };

    expect(present({ settings: { rounding }, items: [line, line, line] })).toMatchObject({ values: { subtotal } });
  });

  it.each(['per-line', 'at-end'])('%s never makes a negative total of a full discount', (rounding) => {
    const items = [{ unitCost: '10.555', quantity: '3' }];

    expect(present({ items, discount: '31.67', taxRate: '10', settings: { rounding } })).toMatchObject({
      values: { tax: '$0.00', total: '$0.00' },
    });
  });
});

describe('the logo of the banner', () => {
  it('is the file of the banner', () => {
    expect(present({})).toMatchObject({
      values: { bannerLogo: expect.stringMatching(/^data:image\/svg\+xml;base64,.{1000}/) as string },
    });
  });

  it('is left out when only the empty stand-in is there', async () => {
    vi.resetModules();
    vi.doMock('@generator/invoice-wise-classic-0001-banner/wise-logo.svg', () => ({ default: '' }));
    const { wiseClassic0001: template } = await import('../index');

    expect(template.present(template.inputSchema.parse(required)).values).toMatchObject({ bannerLogo: '' });
  });
});
