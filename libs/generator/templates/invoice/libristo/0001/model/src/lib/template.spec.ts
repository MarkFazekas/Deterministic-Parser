import { describe, expect, it } from 'vitest';

import { libristo0001 } from '../index';

const required = { template: 'invoice/libristo/0001', currency: 'HUF' };
const order = { settings: { kind: 'order' } };

function present(fields: object): unknown {
  return libristo0001.present(libristo0001.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = libristo0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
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
    { fields: { items: {} }, problem: /^items: Must be a list of items in square brackets$/ },
    { fields: { items: ['Cup'] }, problem: /^items.0: Must be an item in curly brackets/ },
    { fields: { items: [{ code: 'tea 63' }] }, problem: /^items.0.code: Must have only capital letters/ },
    { fields: { items: [{ code: 63 }] }, problem: /^items.0.code: Must be text in quotes$/ },
    { fields: { orderNumber: '3140063-3140063' }, problem: /^orderNumber: Must have only capital letters/ },
    { fields: { orderNumber: 3_140_063 }, problem: /^orderNumber: Must be text in quotes$/ },
    { fields: { discount: '-630' }, problem: /^discount: Must be a number such as 1249.50/ },
    { fields: { settings: 'order' }, problem: /^settings: Must be settings in curly brackets/ },
    { fields: { settings: { kind: 'offer' } }, problem: /^settings.kind: Must be "invoice" or "order"$/ },
    { fields: { vatCurrency: 'Kč' }, problem: /^vatCurrency: Must be the code of an active currency/ },
    { fields: { vatCurrency: 'CZK', exchangeRate: '0.00' }, problem: /^exchangeRate: Must be more than 0$/ },
    { fields: { vatCurrency: 'CZK' }, problem: /^vatCurrency: Must be left out unless there is an exchangeRate$/ },
    { fields: { exchangeRate: '0.07' }, problem: /^exchangeRate: Must be left out unless there is a vatCurrency$/ },
    { fields: { shippingMethod: 'Bicycle' }, problem: /^shippingMethod: Must be left out unless/ },
    { fields: { ...order, shippingMethod: 'Bicycle' }, problem: /^shippingMethod: Must be left out unless/ },
  ])('refuses $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([expect.stringMatching(problem)]);
  });

  it('refuses in an order what only an invoice can have', () => {
    const invoice = {
      invoiceNumber: '63',
      supplyDate: '2027-03-11',
      vatCurrency: 'CZK',
      exchangeRate: '0.07',
      vatNote: 'Scheme 7.',
    };

    expect(problems(invoice)).toStrictEqual([]);
    expect(problems({ ...order, ...invoice })).toStrictEqual(
      Object.keys(invoice).map((field) => `${field}: Must be left out: only an invoice can have it`),
    );
  });
});

describe('amounts', () => {
  it('add up the rows, rounded to a multiple of 5 in forints', () => {
    const items = [
      { description: 'Teapot', code: 'POT-0063-114', price: '13480.555' },
      { quantity: '2.5', price: '735' },
    ];

    expect(present({ items, shipping: '1450', discount: '630.2' })).toMatchObject({
      values: {
        items: [
          { description: 'Teapot', code: { start: 'POT-0063-', end: '114' }, quantity: '1', amount: '13 480,56' },
          { quantity: '2,5', amount: '735,00', sign: 'Ft' },
        ],
        extras: [
          { name: 'Shipping', amount: '1 450,00' },
          { name: 'Discount', amount: '-630,20' },
          { name: 'Rounding', amount: '-0,36' },
        ],
        pieces: '3,5',
        total: { amount: '15 035,00', sign: 'Ft' },
        paid: '-15 035,00 Ft',
        due: '0,00 Ft',
        vatTotal: '15 035,00 Ft',
      },
    });
  });

  it.each([
    { price: '1462.5', rounding: '2,50', total: '1 465,00' },
    { price: '1462.49', rounding: '-2,49', total: '1 460,00' },
  ])('round $price to $total', ({ price, rounding, total }) => {
    expect(present({ items: [{ price }] })).toMatchObject({
      values: { extras: [{ name: 'Rounding', amount: rounding }], total: { amount: total } },
    });
  });

  it('have no row for the rounding when there is none', () => {
    expect(present({ items: [{ price: '1465' }] })).toMatchObject({ values: { extras: [] } });
    expect(present({ currency: 'EUR', items: [{ price: '14.63' }] })).toMatchObject({
      values: { extras: [], total: { amount: '14,63', sign: '€' } },
    });
  });

  it('are converted and rounded row by row for the VAT summary', () => {
    // Each row is worth 0.5 cents more or less than what is printed: 0.105 becomes 0.11, three times.
    const items = [{ price: '1.05' }, { price: '1.05' }, { price: '1.05' }];

    expect(present({ currency: 'EUR', items, vatCurrency: 'CZK', exchangeRate: '0.1' })).toMatchObject({
      values: { vatTotal: '0,33 Kč', vatZero: '0,00 Kč', vatSign: 'Kč', exchangeRate: '0.100000 Kč / 1 €' },
    });
  });

  it('print the code of a currency without a sign', () => {
    expect(present({ currency: 'JPY', items: [{ price: '1234.5' }] })).toMatchObject({
      values: { paid: '-1 235 JPY' },
    });
  });
});

describe('texts', () => {
  it('have the number of the document in the title, with the shop', () => {
    const numbers = { sellerName: 'Kettle', orderNumber: '3140063' };

    expect(present({ ...numbers, invoiceNumber: '270063' })).toMatchObject({ title: 'Kettle: Invoice 270063' });
    expect(present({ ...numbers, ...order })).toMatchObject({ title: 'Kettle: Order 3140063' });
    expect(present({})).toMatchObject({ title: 'Invoice', values: { barcode: '' } });
  });

  it('print dates with points, and a missing one as nothing', () => {
    expect(present({ issueDate: '2027-04-07' })).toMatchObject({ values: { issueDate: '2027.04.07', supplyDate: '' } });
  });
});
