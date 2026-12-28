// cspell:ignore Rechnung Stornorechnung Rabatt März Februar Januar Freitag Dienstag Samstag Montag -- printed German

import { describe, expect, it } from 'vitest';

import { elopage0001 } from '../index';

const required = { template: 'invoice/elopage/0001', currency: 'EUR' };
const reverseCharge = { reverseChargeCountry: 'Testland', reverseChargeRate: '20' };

function present(fields: object): unknown {
  return elopage0001.present(elopage0001.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = elopage0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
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
    { fields: { kind: 'refund' }, problem: 'kind: Must be "invoice" or "cancellation"' },
    { fields: { items: {} }, problem: 'items: Must be a list of items in square brackets' },
    {
      fields: { items: ['Course'] },
      problem:
        'items.0: Must be an item in curly brackets, such as { "description": "Online course", "unitCost": "5" }',
    },
    {
      fields: { settings: 1 },
      problem: 'settings: Must be settings in curly brackets, such as { "language": "de" }',
    },
    { fields: { settings: { language: 'fr' } }, problem: 'settings.language: Must be "en" or "de"' },
    {
      fields: { settings: { dateFormat: 'MM/DD/YYYY' } },
      problem: 'settings.dateFormat: Must be "D. MMMM YYYY" or "DD.MM.YYYY"',
    },
    { fields: { settings: { footer: 'yes' } }, problem: 'settings.footer: Must be true or false, without quotes' },
    {
      fields: { cardLastDigits: '4000000000000002' },
      problem: 'cardLastDigits: Must be the last four digits of the card, such as "0002"',
    },
    { fields: { cardLastDigits: 2 }, problem: 'cardLastDigits: Must be text in quotes' },
    {
      fields: { paymentUpdatedTime: '24:00' },
      problem: 'paymentUpdatedTime: Must be a time from 00:00 to 23:59, such as "09:05"',
    },
    { fields: { paymentUpdatedTime: 9 }, problem: 'paymentUpdatedTime: Must be text in quotes' },
  ])('says what belongs in $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([problem]);
  });

  it.each([
    { fields: { cancelledInvoiceNumber: '1' }, problem: 'cancelledInvoiceNumber: Is only printed on a cancellation' },
    {
      fields: { kind: 'cancellation', cancelledInvoiceDate: '2026-12-27' },
      problem: 'cancelledInvoiceDate: Is only printed with the number of the cancelled invoice',
    },
    {
      fields: { ...reverseCharge, taxRate: '20' },
      problem: 'taxRate: Must be 0 with a reverse charge, because the customer pays the VAT',
    },
    {
      fields: { reverseChargeCountry: 'Testland' },
      problem: 'reverseChargeRate: Is required with the country of the reverse charge',
    },
    {
      fields: { reverseChargeRate: '20' },
      problem: 'reverseChargeRate: Is only printed with the country of the reverse charge',
    },
    {
      fields: { reverseChargeAmount: '20' },
      problem: 'reverseChargeAmount: Is only printed with the country of the reverse charge',
    },
    {
      fields: { reverseChargeNote: 'Note' },
      problem: 'reverseChargeNote: Is only printed with the country of the reverse charge',
    },
    {
      fields: { ...reverseCharge, reverseChargeAmount: '1.005' },
      problem: 'reverseChargeAmount: Must not have more than 2 decimals, like every amount in EUR',
    },
    {
      fields: { items: [{ unitCost: '1', quantity: '1', discountCode: 'SPRING10' }] },
      problem: 'items.0.discountCode: Is only printed with a discount',
    },
    {
      fields: { items: [{}, { unitCost: '1', quantity: '1', discount: '0.005' }] },
      problem: 'items.1.discount: Must not have more than 2 decimals, like every amount in EUR',
    },
  ])('rejects what contradicts another field: $problem', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([problem]);
  });

  it('allows a discount up to the printed price of its item', () => {
    const item = { unitCost: '10.885', quantity: '3' };

    expect(problems({ items: [{ ...item, discount: '32.66' }] })).toStrictEqual([]);
    expect(problems({ items: [{ ...item, discount: '32.67' }] })).toStrictEqual([
      'items.0.discount: Must not be larger than the price of the item, which is 32.66',
    ]);
  });

  it('does not calculate with invalid numbers', () => {
    expect(problems({ items: [{ unitCost: 'ten', discount: '5' }] })).toStrictEqual([
      expect.stringMatching(/^items\.0\.unitCost: /),
    ]);
  });
});

describe('amounts', () => {
  const items = [{ unitCost: '1249.995', quantity: '2.5', discount: '24.9' }, { unitCost: '3' }];

  it('are printed with a point for thousands and a comma for decimals', () => {
    expect(present({ items, taxRate: '19' })).toMatchObject({
      values: {
        items: [
          {
            unitCost: '1.249,995 €',
            quantity: '2,5',
            grossUnitCost: '1.487,49 €',
            amount: '3.718,74 €',
            discounts: [{ description: 'Discount', quantity: '1', unitCost: '-24,90 €', amount: '-29,63 €' }],
          },
          { unitCost: '3,00 €', quantity: '0', amount: '0,00 €', discounts: [] },
        ],
        taxRate: '19,00 %',
        net: '3.100,09 €',
        tax: '589,02 €',
        total: '3.689,11 €',
        totalWithCode: '3.689,11 EUR',
        waivedTax: '',
      },
    });
  });

  it('have the opposite sign in a cancellation, but no negative zero', () => {
    expect(present({ kind: 'cancellation', items, ...reverseCharge })).toMatchObject({
      values: {
        items: [
          { unitCost: '-1.249,995 €', discounts: [{ unitCost: '24,90 €', amount: '24,90 €' }] },
          { amount: '0,00 €' },
        ],
        net: '-3.100,09 €',
        tax: '0,00 €',
        total: '-3.100,09 €',
        waivedTax: '-620,02 €',
      },
    });
  });

  it.each([
    { currency: 'JPY', total: '1.235 JPY' },
    { currency: 'USD', total: '1.234,50 $' },
    { currency: 'KWD', total: '1.234,500 KWD' },
  ])('end with the sign or the code: $total', ({ currency, total }) => {
    expect(present({ currency, items: [{ unitCost: '1234.5', quantity: '1' }] })).toMatchObject({ values: { total } });
  });

  it('of the waived tax can come from the seller', () => {
    expect(present({ items, ...reverseCharge, reverseChargeAmount: '620.01' })).toMatchObject({
      values: { waivedTax: '620,01 €' },
    });
  });

  it.each([
    { reverseChargeRate: '20', printed: '20.0%' },
    { reverseChargeRate: '5.25', printed: '5.25%' },
  ])('name the rate of the waived tax as $printed', ({ reverseChargeRate, printed }) => {
    expect(present({ ...reverseCharge, reverseChargeRate })).toMatchObject({ values: { reverseChargeRate: printed } });
  });
});

describe('texts', () => {
  it.each([
    { kind: 'invoice', language: 'en', title: 'Invoice 7' },
    { kind: 'cancellation', language: 'en', title: 'Cancellation invoice 7' },
    { kind: 'invoice', language: 'de', title: 'Rechnung 7' },
    { kind: 'cancellation', language: 'de', title: 'Stornorechnung 7' },
  ])('name the $kind in $language', ({ kind, language, title }) => {
    expect(present({ kind, invoiceNumber: '7', settings: { language } })).toMatchObject({ title });
  });

  it.each([
    { fields: { productType: 'Online course' }, details: 'Online course' },
    { fields: { performanceDate: '2027-01-05' }, details: 'performance period: 5. January 2027' },
    {
      fields: { productType: 'Online course', performanceDate: '2027-01-05' },
      details: 'Online course, performance period: 5. January 2027',
    },
  ])('describe the item below it: $details', ({ fields, details }) => {
    expect(present({ items: [fields] })).toMatchObject({ values: { items: [{ details, rowCount: 2 }] } });
  });

  it('put the code of a discount in brackets', () => {
    const items = [{ unitCost: '5', quantity: '1', discount: '1', discountCode: 'SPRING10' }];

    expect(present({ items, settings: { language: 'de' } })).toMatchObject({
      values: { items: [{ rowCount: 2, discounts: [{ description: 'Rabatt (SPRING10)' }] }] },
    });
  });

  it("use the seller's own note if there is one", () => {
    expect(present(reverseCharge)).toMatchObject({
      values: { reverseChargeNote: expect.stringMatching(/^Recipient of the service/) as string },
    });
    expect(present({ ...reverseCharge, reverseChargeNote: 'Own note' })).toMatchObject({
      values: { reverseChargeNote: 'Own note' },
    });
  });
});

describe('dates', () => {
  it.each([
    { language: 'en', dateFormat: 'D. MMMM YYYY', issueDate: '5. March 2027', paymentDate: '5. March 2027' },
    { language: 'en', dateFormat: 'DD.MM.YYYY', issueDate: '5. March 2027', paymentDate: '05.03.2027' },
    { language: 'de', dateFormat: 'D. MMMM YYYY', issueDate: '5. März 2027', paymentDate: '5. März 2027' },
  ])('are printed in $language as $dateFormat', ({ language, dateFormat, ...printed }) => {
    const settings = { language, dateFormat };

    expect(present({ settings, issueDate: '2027-03-05', paymentDate: '2027-03-05' })).toMatchObject({
      values: { ...printed, hasPayment: true },
    });
  });

  it.each([
    { language: 'en', date: '2027-03-05', time: '08:15', printed: 'March 05, 2027 08:15' },
    { language: 'en', date: '2027-03-05', time: undefined, printed: 'March 05, 2027' },
    { language: 'en', date: undefined, time: '08:15', printed: '08:15' },
    { language: 'en', date: undefined, time: undefined, printed: '' },
    { language: 'de', date: '2027-03-05', time: '08:15', printed: 'Freitag, 05. März 2027, 08:15 Uhr' },
    { language: 'de', date: '2028-02-29', time: undefined, printed: 'Dienstag, 29. Februar 2028' },
    { language: 'de', date: '2000-01-01', time: undefined, printed: 'Samstag, 01. Januar 2000' },
    { language: 'de', date: '2100-03-01', time: undefined, printed: 'Montag, 01. März 2100' },
  ])('of the last change are printed as "$printed"', ({ language, date, time, printed }) => {
    const document = { settings: { language }, paymentUpdatedDate: date, paymentUpdatedTime: time };

    expect(present(document)).toMatchObject({ values: { paymentUpdated: printed, hasPayment: printed !== '' } });
  });
});
