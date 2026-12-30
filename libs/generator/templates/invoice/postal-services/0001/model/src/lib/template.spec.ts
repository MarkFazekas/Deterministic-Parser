import { describe, expect, it } from 'vitest';

import { postalServices0001 } from '../index';

const required = { template: 'invoice/postal-services/0001', currency: 'HUF' };

function present(fields: object): unknown {
  return postalServices0001.present(postalServices0001.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = postalServices0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
  return issues.map(({ path, message }) => `${path.join('.')}: ${message}`);
}

describe('input', () => {
  it('needs only the template name and the currency', () => {
    expect(problems({})).toStrictEqual([]);
    expect(problems({ template: undefined, currency: undefined })).toStrictEqual([
      expect.stringMatching(/^template: /),
      'currency: Must be the code of an active currency, such as "HUF"',
    ]);
  });

  it.each([
    { fields: { settings: {} }, problem: /settings/ },
    { fields: { invoiceNumber: 'W'.repeat(61) }, problem: /^invoiceNumber: Must have at most 60 characters/ },
    { fields: { footer: 'W'.repeat(241) }, problem: /^footer: Must have at most 240 characters/ },
    { fields: { footer: 'One\nTwo\nThree\nFour' }, problem: /^footer: Must have at most 3 lines/ },
    { fields: { items: {} }, problem: /^items: Must be a list of items in square brackets$/ },
    { fields: { items: ['Moon'] }, problem: /^items.0: Must be an item in curly brackets/ },
    { fields: { items: [{ pricePer: 100 }] }, problem: /^items.0.pricePer: Must be a whole number in quotes/ },
    { fields: { items: [{ discount: '5' }] }, problem: /^items.0: Must be an item in curly brackets/ },
    { fields: { offices: {} }, problem: /^offices: Must be a list of post offices in square brackets$/ },
    { fields: { offices: ['Hill'] }, problem: /^offices.0: Must be a post office in curly brackets/ },
    { fields: { offices: [{ days: {} }] }, problem: /^offices.0.days: Must be a list of days/ },
    { fields: { offices: [{ days: ['2027-03-09'] }] }, problem: /^offices.0.days.0: Must be a day in curly brackets/ },
  ])('refuses $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([expect.stringMatching(problem)]);
  });

  it.each(['0', '-1', '1.5', '01', '1000000', ''])('refuses a price for %j units', (pricePer) => {
    expect(problems({ items: [{ pricePer }] })).toStrictEqual([
      'items.0.pricePer: Must be a whole number from 1 to 999999, such as 1000',
    ]);
  });
});

describe('an item', () => {
  it('has a line for the price of several units', () => {
    const item = { unit: 'PC', quantity: '1250', unitPrice: '36420', pricePer: '1000', vatRate: '20' };

    expect(present({ items: [item, { ...item, pricePer: '1' }, { pricePer: '50' }] })).toMatchObject({
      values: {
        items: [
          { quantity: '1.250', unitPrice: '36.420', priceBase: 'HUF/1.000 PC', net: '45.525', vat: '9.105' },
          { priceBase: '', net: '45.525.000' },
          { quantity: '1', unitPrice: '0', priceBase: 'HUF/50', net: '0', vatRate: '0%' },
        ],
      },
    });
  });

  it('prints all digits of its numbers with a comma', () => {
    expect(present({ items: [{ quantity: '2.50', unitPrice: '1234.567', vatRate: '7.5' }] })).toMatchObject({
      values: { items: [{ quantity: '2,5', unitPrice: '1.234,567', net: '3.086', vatRate: '7,5%' }] },
    });
  });
});

describe('the VAT', () => {
  const item = { unitPrice: '52', vatRate: '20' };

  it('of the largest item takes the difference to the VAT of the sum', () => {
    // 10.4, 10.4 and 12.4 are 32 when each is rounded, but 20% of 166 is 33.2.
    expect(present({ items: [item, { ...item, unitPrice: '62' }, item] })).toMatchObject({
      values: {
        items: [
          { vat: '10', gross: '62' },
          { vat: '13', gross: '75' },
          { vat: '10', gross: '62' },
        ],
        total: { net: '166', vat: '33', gross: '199' },
      },
    });
  });

  it('of the first of several equal items takes a negative difference', () => {
    // 10.6 and 10.6 are 22 when each is rounded, but 20% of 106 is 21.2.
    const equal = { ...item, unitPrice: '53' };

    expect(present({ items: [equal, equal] })).toMatchObject({
      values: { items: [{ vat: '10' }, { vat: '11' }], total: { vat: '21' } },
    });
  });

  it('has a row for each rate, in the order of the items', () => {
    const items = [
      { unitPrice: '400', vatRate: '7.5' },
      { unitPrice: '100', vatRate: '20' },
      { unitPrice: '800', vatRate: '7.50' },
    ];

    expect(present({ items })).toMatchObject({
      values: {
        vatGroups: [
          { rate: '7,5%', net: '1.200', vat: '90', gross: '1.290' },
          { rate: '20%', net: '100', vat: '20', gross: '120' },
        ],
        total: { net: '1.300', vat: '110', gross: '1.410' },
      },
    });
  });
});

it.each([
  { currency: 'HUF', gross: '1.235', zero: '0' },
  { currency: 'EUR', gross: '1.234,57', zero: '0,00' },
  { currency: 'KWD', gross: '1.234,568', zero: '0,000' },
])('prints the decimals of $currency', ({ currency, gross, zero }) => {
  expect(present({ currency, items: [{ unitPrice: '1234.5678' }] })).toMatchObject({
    values: { total: { gross }, zero },
  });
});

it('adds up the days of the post offices', () => {
  const offices = [
    {
      name: 'Hill',
      periodStart: '2027-02-01',
      grossAmount: '3601',
      reducedGrossAmount: '3600',
      days: [{ date: '2027-02-06', amount: '1000' }, { amount: '2000' }],
    },
    { grossAmount: '14' },
  ];

  expect(present({ offices })).toMatchObject({
    values: {
      offices: [
        {
          periodStart: '2027.02.01',
          periodEnd: '',
          net: '3.000',
          gross: '3.601',
          reducedGross: '3.600',
          days: [
            { date: '2027.02.06', amount: '1.000' },
            { date: '', amount: '2.000' },
          ],
        },
        { net: '0', gross: '14', reducedGross: '14', days: [] },
      ],
      officeTotal: '3.000',
      hasDetails: true,
    },
  });
});

describe('texts', () => {
  it('name the seller and the number in the title', () => {
    expect(present({ sellerName: 'Moon Rental', invoiceNumber: 'MR-63' })).toMatchObject({
      title: 'Moon Rental: Invoice MR-63',
    });
    expect(present({})).toMatchObject({ title: 'Invoice', values: { buyer: '', hasDetails: false } });
  });

  it('print the buyer where another address is missing', () => {
    const buyer = { buyerName: 'Casey Example', buyerAddress: '35 Placeholder Lane' };

    expect(present({ ...buyer, siteAddress: 'Workshop' })).toMatchObject({
      values: { mailingAddress: 'Casey Example\n35 Placeholder Lane', siteAddress: 'Workshop' },
    });
    expect(present({ ...buyer, mailingAddress: 'Letter box' })).toMatchObject({
      values: { mailingAddress: 'Letter box', siteAddress: 'Casey Example\n35 Placeholder Lane' },
    });
  });

  it.each([
    { invoiceNumber: ' 63 ', reference: { before: 'Say ', number: '63', after: ' or 63' } },
    { invoiceNumber: '64', reference: { before: 'Say 63 or 63', number: '', after: '' } },
    { invoiceNumber: ' ', reference: { before: 'Say 63 or 63', number: '', after: '' } },
  ])('find the number $invoiceNumber in the note on the reference', ({ invoiceNumber, reference }) => {
    expect(present({ invoiceNumber, referenceNote: 'Say 63 or 63' })).toMatchObject({
      values: { reference, hasDetails: true },
    });
  });

  it('open the last page for a note on the payment', () => {
    expect(present({ paymentNote: 'Thanks.' })).toMatchObject({ values: { hasDetails: true } });
  });
});
