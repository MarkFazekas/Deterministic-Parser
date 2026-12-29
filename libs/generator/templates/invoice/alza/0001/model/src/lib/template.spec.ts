import { describe, expect, it } from 'vitest';

import { alza0001 } from '../index';

const required = { template: 'invoice/alza/0001', currency: 'HUF' };

function present(fields: object): unknown {
  return alza0001.present(alza0001.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = alza0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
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
    { fields: { items: {} }, problem: 'items: Must be a list of items in square brackets' },
    {
      fields: { items: ['Widget'] },
      problem: 'items.0: Must be an item in curly brackets, such as { "description": "Widget", "unitPrice": "5" }',
    },
    { fields: { erasureCodes: '014' }, problem: 'erasureCodes: Must be a list of codes in square brackets' },
    {
      fields: { erasureCodes: ['014'] },
      problem: 'erasureCodes.0: Must be a code in curly brackets, such as { "product": "BT204", "code": "SAMPLE-014" }',
    },
    { fields: { offers: 'cleaning' }, problem: 'offers: Must be a list of offers in square brackets' },
    {
      fields: { offers: ['cleaning'] },
      problem: 'offers.0: Must be an offer in curly brackets, such as { "service": "yearly cleaning", "price": "5" }',
    },
    {
      fields: { settings: 'credit-note' },
      problem: 'settings: Must be settings in curly brackets, such as { "kind": "credit-note" }',
    },
    { fields: { settings: { kind: 'credit' } }, problem: 'settings.kind: Must be "invoice" or "credit-note"' },
    {
      fields: { items: [{ unitPrice: 5 }] },
      problem: 'items.0.unitPrice: Must be a decimal number in quotes, such as "1249.50"',
    },
    {
      fields: { items: [{ unitPrice: '1,5' }] },
      problem:
        'items.0.unitPrice: Must be a number such as 1249.50, or -1249.50 for a credit, without thousands separator',
    },
    {
      fields: { items: [{ unitPrice: '-1234567890' }] },
      problem: 'items.0.unitPrice: Must have at most 9 digits before the point and 6 after it',
    },
    { fields: { items: [{ quantity: '0.00' }] }, problem: 'items.0.quantity: Must be more than 0' },
    { fields: { offersNote: 'Knock first.' }, problem: 'offersNote: Must be left out without offers' },
    { fields: { documentNumber: 14 }, problem: 'documentNumber: Must be text in quotes' },
    {
      fields: { documentNumber: 'Bird 14' },
      problem:
        'documentNumber: Must have only capital letters A to Z, digits, spaces and - . $ / + %, because it is printed as a barcode',
    },
    {
      fields: { documentNumber: 'B'.repeat(21) },
      problem: 'documentNumber: Must have at most 20 characters, because it is printed as a barcode',
    },
  ])('refuses $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([problem]);
  });

  it('refuses the fields of the other kind', () => {
    const ofInvoice = {
      receivedDate: '2027-03-17',
      bankName: 'Example Bank',
      iban: 'EX14',
      bic: 'EXAMPLE0',
      bankAccount: '14',
      paymentNote: 'Second of three parts.',
      erasureCodes: [{}],
      note: 'The hook is in the bag.',
      legalNote: 'Every plank is different.',
      offers: [{}],
      offersNote: 'Ladders stay here.',
      advertTitle: 'Paint shelf',
      advertText: 'Blue paint is back.',
      advertLink: 'birds.example.com',
    };
    const ofCredit = { originalInvoiceNumber: 'BIRD-27-0398', originalInvoiceDate: '2027-02-19' };

    expect(problems(ofInvoice)).toStrictEqual([]);
    expect(problems({ ...ofInvoice, ...ofCredit })).toStrictEqual(
      Object.keys(ofCredit).map((field) => `${field}: Must be left out: only a credit note can have it`),
    );
    expect(problems({ ...ofCredit, settings: { kind: 'credit-note' } })).toStrictEqual([]);
    expect(problems({ ...ofInvoice, settings: { kind: 'credit-note' } })).toStrictEqual(
      Object.keys(ofInvoice).map((field) => `${field}: Must be left out: only an invoice can have it`),
    );
  });

  it('refuses a credit note whose prices add up to more than 0, but not a single positive price', () => {
    const discount = { unitPrice: '60' };
    const credit = { settings: { kind: 'credit-note' }, items: [{ unitPrice: '-240' }, discount] };

    expect(problems(credit)).toStrictEqual([]);
    expect(problems({ ...credit, items: [{ unitPrice: '-60' }, discount] })).toStrictEqual([]);
    expect(problems({ ...credit, items: [{ unitPrice: '-60' }, { ...discount, quantity: '2' }] })).toStrictEqual([
      'items.1.unitPrice: Must have a minus, because the total of a credit note cannot be positive',
    ]);
  });
});

describe('amounts', () => {
  it('takes the VAT out of the price, and the net price of one unit out of the rounded net amount', () => {
    const items = [
      { quantity: '3', unitPrice: '1240.5', vatRate: '20' },
      { quantity: '1', unitPrice: '-100', vatRate: '5.50' },
      { unitPrice: '16' },
    ];

    expect(present({ items })).toMatchObject({
      values: {
        items: [
          { quantity: '3', unitNet: '1 033,75', net: '3 101,25', vat: '620,25', vatRate: '20', gross: '3 721,50' },
          { quantity: '1', unitNet: '-94,79', net: '-94,79', vat: '-5,21', vatRate: '5,5', gross: '-100,00' },
          { quantity: '1', unitNet: '16,00', net: '16,00', vat: '0,00', vatRate: '0', gross: '16,00' },
        ],
      },
    });
  });

  it('adds the VAT up by rate, from high to low', () => {
    const items = [
      { unitPrice: '105', vatRate: '5' },
      { unitPrice: '120', vatRate: '20' },
      { unitPrice: '210', vatRate: '5.0' },
      { unitPrice: '16' },
    ];

    expect(present({ items })).toMatchObject({
      values: {
        vatGroups: [
          { rate: '20 %', net: '100,00', vat: '20,00' },
          { rate: '5 %', net: '300,00', vat: '15,00' },
          { rate: '0 %', net: '16,00', vat: '0,00' },
        ],
      },
    });
  });

  it('prints the VAT summary of a credit note without the minus of its rows', () => {
    const items = [
      { unitPrice: '-240', vatRate: '20' },
      { unitPrice: '60', vatRate: '20' },
    ];

    expect(present({ items, settings: { kind: 'credit-note' } })).toMatchObject({
      values: {
        items: [{ net: '-200,00' }, { net: '50,00' }],
        vatGroups: [{ net: '150,00', vat: '30,00' }],
        total: '-180,00',
      },
    });
    expect(present({ items })).toMatchObject({ values: { vatGroups: [{ net: '-150,00', vat: '-30,00' }] } });
  });

  it.each([
    { currency: 'HUF', unitPrice: '8644.99', rounding: '-4,99', payable: '8 640,00' },
    { currency: 'HUF', unitPrice: '8645', rounding: '5,00', payable: '8 650,00' },
    { currency: 'HUF', unitPrice: '-8646', rounding: '-4,00', payable: '-8 650,00' },
    { currency: 'EUR', unitPrice: '8644.99', rounding: '0,00', payable: '8 644,99' },
  ])('rounds $unitPrice $currency to $payable', ({ currency, unitPrice, rounding, payable }) => {
    expect(present({ currency, items: [{ unitPrice }] })).toMatchObject({ values: { rounding, payable } });
  });
});

describe('texts', () => {
  it('name the seller, the kind and the number in the title', () => {
    const fields = { sellerName: 'Brightwater', documentNumber: 'BACK-27-0032', settings: { kind: 'credit-note' } };

    expect(present(fields)).toMatchObject({
      title: 'Brightwater: Credit note - BACK-27-0032',
      values: { heading: 'Credit note - BACK-27-0032', kindName: 'Credit note', barcode: { points: 135.75 } },
    });
    expect(present({ documentNumber: ' ' })).toMatchObject({ title: 'Invoice', values: { barcode: '' } });
  });

  it('formats the dates, and that of the original invoice in another way', () => {
    const dates = { issueDate: '2027-03-09', originalInvoiceDate: '2027-02-19' };

    expect(present({ ...dates, settings: { kind: 'credit-note' } })).toMatchObject({
      values: { issueDate: '2027.03.09', dueDate: '', originalInvoiceDate: '19.02.2027' },
    });
  });

  it('joins the details of the seller, without the missing ones', () => {
    const seller = { sellerAddress: '14 Example Street', sellerTaxNumber: '00000014-0-00', sellerPhone: ' ' };

    expect(present(seller)).toMatchObject({
      values: { sellerDetails: '14 Example Street, Tax no.: 00000014-0-00' },
    });
  });

  it('prints an offer without a space in its price, and leaves out what it lacks', () => {
    const offers = [{ service: 'cleaning', price: '12480', availableUntil: '2027-04-22' }, { product: 'Feeder:' }];

    expect(present({ offers })).toMatchObject({
      values: {
        offers: [
          { service: 'cleaning', price: '12480,00', availableUntil: '2027.04.22' },
          { product: 'Feeder:', price: '', availableUntil: '' },
        ],
      },
    });
  });

  it('keeps the empty lines within the terms', () => {
    expect(present({ terms: 'Face it east.\r\n\nKnock first.\n' })).toMatchObject({
      values: { terms: ['Face it east.', '', 'Knock first.'] },
    });
    expect(present({ terms: ' \n' })).toMatchObject({ values: { terms: [] } });
  });

  it.each([
    { fields: {}, hasAdvert: false },
    { fields: { advertLink: 'birds.example.com' }, hasAdvert: true },
  ])('has an advertisement with any of its fields: $hasAdvert', ({ fields, hasAdvert }) => {
    expect(present(fields)).toMatchObject({ values: { hasAdvert } });
  });
});
