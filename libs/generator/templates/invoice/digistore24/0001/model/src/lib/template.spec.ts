import { describe, expect, it } from 'vitest';

import { digistore240001 } from '../index';

const required = { template: 'invoice/digistore24/0001', currency: 'USD' };
const creditNote = { invoiceKind: 'credit-note' };

function present(fields: object): unknown {
  return digistore240001.present(digistore240001.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = digistore240001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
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
    {
      fields: { serviceDate: '12/27/2026' },
      problem: 'serviceDate: Must be an existing date in the form "2026-12-27"',
    },
    { fields: { notes: null }, problem: 'notes: Must be text in quotes' },
    { fields: { items: {} }, problem: 'items: Must be a list of items in square brackets' },
    {
      fields: { items: ['Widget'] },
      problem: 'items.0: Must be an item in curly brackets, such as { "description": "Widget", "unitCost": "5" }',
    },
    {
      fields: { settings: 1 },
      problem: 'settings: Must be settings in curly brackets, such as { "invoiceKind": "credit-note" }',
    },
    {
      fields: { settings: { invoiceKind: 'receipt' } },
      problem: 'settings.invoiceKind: Must be "invoice" or "credit-note"',
    },
    { fields: { settings: { rounding: 'never' } }, problem: 'settings.rounding: Must be "per-line" or "at-end"' },
    {
      fields: { settings: { dateFormat: 'DD/MM/YYYY' } },
      problem: 'settings.dateFormat: Must be "MM/DD/YYYY", "YYYY-MM-DD" or "DD MMM YYYY"',
    },
    { fields: { discountRate: '100.5' }, problem: 'discountRate: Must not be more than 100' },
    {
      fields: { originalInvoiceNumber: 'INV-1' },
      problem: 'originalInvoiceNumber: Must be left out unless the setting invoiceKind is "credit-note"',
    },
  ])('says what belongs in $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([problem]);
  });

  it.each([
    { field: 'sellerName', length: 80 },
    { field: 'sellerAddress', length: 180 },
    { field: 'sellerEmail', length: 80 },
    { field: 'sellerTaxIds', length: 180 },
    { field: 'sellerWebsite', length: 80 },
  ])('limits $field, which the footer repeats, to $length characters', ({ field, length }) => {
    expect(problems({ [field]: 'x'.repeat(length) })).toStrictEqual([]);
    expect(problems({ [field]: 'x'.repeat(length + 1) })).toStrictEqual([
      `${field}: Must have at most ${String(length)} characters`,
    ]);
  });

  it('accepts the number of the original invoice in a credit note', () => {
    expect(problems({ settings: creditNote, originalInvoiceNumber: 'INV-1' })).toStrictEqual([]);
  });

  it('takes the discount as an amount or in percent, but not both', () => {
    const items = [{ unitCost: '100', quantity: '1' }];

    expect(problems({ items, discount: '5', discountRate: '0' })).toStrictEqual([]);
    expect(problems({ items, discount: '0', discountRate: '100' })).toStrictEqual([]);
    expect(problems({ items, discount: '5', discountRate: '10' })).toStrictEqual([
      'discountRate: Must be left out when the discount is given as an amount',
    ]);
  });

  it('allows a discount up to the printed sum of the items', () => {
    const items = [{ unitCost: '10.555', quantity: '3' }];

    expect(problems({ items, discount: '31.67' })).toStrictEqual([]);
    expect(problems({ items, discount: '31.68' })).toStrictEqual([
      'discount: Must not be larger than the sum of the items, which is 31.67',
    ]);
  });

  it.each([
    { currency: 'JPY', accepted: '5.00', rejected: '5.5', decimals: 0 },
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
  const sale = {
    issueDate: '2027-03-14',
    serviceDate: '2027-01-05',
    items: [
      { productNumber: '100234', description: 'Course', unitCost: '1250', quantity: '2.0' },
      { unitCost: '10.5550', quantity: '1.5' },
    ],
    discountCode: 'SAMPLE',
    discountRate: '12.50',
    taxCountry: 'Sampleland',
    taxRate: '8.250',
  };

  it('prints an invoice as the original does', () => {
    expect(present({ ...sale, invoiceNumber: 'INV-1' })).toMatchObject({
      title: 'Tax Invoice INV-1',
      values: {
        labels: { heading: 'Tax Invoice', number: 'Invoice no', net: 'Net sum', total: 'Total sum' },
        isCreditNote: false,
        issueDate: '03/14/2027',
        serviceDate: '01/05/2027',
        items: [
          {
            productNumber: '100234',
            description: 'Course',
            unitCost: 'USD 1,250.00',
            quantity: '2',
            amount: 'USD 2,500.00',
          },
          { productNumber: '', description: '', unitCost: 'USD 10.555', quantity: '1.5', amount: 'USD 15.83' },
        ],
        discount: 'USD -314.48',
        discountRate: '-12.5%',
        net: 'USD 2,201.35',
        taxRate: '8.25%',
        tax: 'USD 181.61',
        total: 'USD 2,382.96',
      },
    });
  });

  it('prints the amounts of a credit note with the opposite sign and its own labels', () => {
    const { items } = sale;

    expect(present({ settings: creditNote, invoiceNumber: 'CN-1', items, discount: '15.83' })).toMatchObject({
      title: 'Credit note due to cancellation CN-1',
      values: {
        labels: { number: 'Credit note no.', net: 'Credit note amount (net)', total: 'Payout amount' },
        isCreditNote: true,
        items: [
          { unitCost: 'USD -1,250.00', quantity: '2', amount: 'USD -2,500.00' },
          { unitCost: 'USD -10.555', quantity: '1.5', amount: 'USD -15.83' },
        ],
        discount: 'USD 15.83',
        discountRate: '',
        net: 'USD -2,500.00',
        tax: 'USD 0.00',
        total: 'USD -2,500.00',
      },
    });
  });

  it.each(['invoice', 'credit-note'])('prints an empty %s as zero without a sign, and no discount', (invoiceKind) => {
    expect(present({ settings: { invoiceKind } })).toMatchObject({
      values: { items: [], discount: '', net: 'USD 0.00', taxRate: '0%', tax: 'USD 0.00', total: 'USD 0.00' },
    });
  });

  it('prints a discount code that took nothing off', () => {
    expect(present({ discountCode: 'GIFT' })).toMatchObject({ values: { discount: 'USD 0.00', discountRate: '' } });
  });

  it('writes the seller on one line where the original does, without empty lines', () => {
    const seller = { sellerName: 'Brightwater', sellerAddress: ' 14 Example Street \n\nSample City\n' };

    expect(present({ ...seller, sellerEmail: 'help@example.com', sellerTaxIds: 'VAT ID 1\nVAT ID 2' })).toMatchObject({
      values: {
        sellerAddress: '14 Example Street\nSample City',
        sender: 'Brightwater • 14 Example Street • Sample City',
        imprint: 'Brightwater | 14 Example Street | Sample City | help@example.com',
        sellerTaxIds: 'VAT ID 1 | VAT ID 2',
      },
    });
  });

  it.each([
    { currency: 'JPY', unitCost: 'JPY 1,234.5', total: 'JPY 1,235' },
    { currency: 'EUR', unitCost: 'EUR 1,234.50', total: 'EUR 1,234.50' },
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
    const dates = { issueDate: '2027-01-05', serviceDate: '2027-01-05' };

    expect(present({ ...dates, settings: { dateFormat } })).toMatchObject({
      values: { issueDate, serviceDate: issueDate },
    });
  });
});

describe('rounding', () => {
  const items = [{ unitCost: '10.555', quantity: '3' }];

  it.each([
    { rounding: undefined, total: 'USD 29.34' },
    { rounding: 'per-line', total: 'USD 29.34' },
    { rounding: 'at-end', total: 'USD 29.33' },
  ])('$rounding gives $total', ({ rounding, total }) => {
    expect(present({ items, discount: '5', taxRate: '10', settings: { rounding } })).toMatchObject({
      values: { items: [{ amount: 'USD 31.67' }], net: 'USD 26.67', tax: 'USD 2.67', total },
    });
  });

  it.each(['per-line', 'at-end'])('%s never makes a negative total of a full discount', (rounding) => {
    expect(present({ items, discount: '31.67', taxRate: '10', settings: { rounding } })).toMatchObject({
      values: { net: 'USD 0.00', tax: 'USD 0.00', total: 'USD 0.00' },
    });
  });
});
