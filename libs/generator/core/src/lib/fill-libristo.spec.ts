import { expect, it } from 'vitest';

import { fillDocument } from '../index';

const minimal = { template: 'invoice/libristo/0001', currency: 'HUF' };

/** The lines of text that a reader sees. */
function fillLines(document: object): string[] {
  const outcome = fillDocument(document);
  const html = outcome.ok ? outcome.html : JSON.stringify(outcome.problems);
  return html
    .slice(html.indexOf('<body>'))
    .split(/[<\n]/)
    .map((line) => line.slice(line.indexOf('>') + 1).trim())
    .filter((line) => line !== '');
}

const tableHeader = [
  ['Description', 'Qty', 'VAT', 'rate'],
  ['Total price', 'without VAT', 'Total price', 'without VAT'],
].flat();
const document = {
  ...minimal,
  orderNumber: '3140063',
  issueDate: '2027-05-24',
  sellerName: 'Kettle & Fern',
  sellerAddress: '14 Example Street',
  sellerCompanyNumber: '00000014',
  sellerTaxNumber: 'XX00000014',
  sellerRegistration: 'Member 14',
  buyerName: 'Northfield Test Museum',
  buyerAddress: '240 Sample Avenue',
  buyerCompanyNumber: '00000200',
  buyerTaxNumber: 'YY00000200',
  recipientName: 'Casey Example',
  recipientAddress: '35 Placeholder Lane',
  shareNote: 'Water first.',
  shareTag: '#fern-friday',
  packingCode: 'Shelf C',
  carrierCode: 'BIKE-7',
  items: [
    { description: 'Teapot', code: 'POT-0063-114', quantity: '2', price: '8640.5' },
    { description: 'Cup', price: '735' },
  ],
  shipping: '1450',
  shippingMethod: 'Bicycle',
  discount: '630',
  email: 'kettle@example.com',
  phone: '+00 555 0114',
  website: 'www.example.com',
};

const parties = [
  ['Buyer:', 'Northfield Test Museum', '240 Sample Avenue', 'Company no.:', '00000200', 'Tax no.:', 'YY00000200'],
  ['Deliver to:', 'Casey Example', '35 Placeholder Lane', 'Water first.', '#fern-friday'],
].flat();
const rows = [
  ['Teapot', 'POT-0063-', '114', '2', '0 %', '8 640,50 Ft', '8 640,50', 'Ft'],
  ['Cup', '1', '0 %', '735,00 Ft', '735,00', 'Ft'],
  ['Shipping', '- Bicycle', '1', '0 %', '1 450,00 Ft', '1 450,00', 'Ft'],
  ['Discount', '1', '0 %', '-630,00 Ft', '-630,00', 'Ft'],
  ['Rounding', '1', '0 %', '-0,50 Ft', '-0,50', 'Ft'],
].flat();
const bottom = ['Thank you!', 'kettle@example.com', '|', '+00 555 0114', '|', 'www.example.com'];

it('prints every label and value of an invoice in reading order', () => {
  const invoice = {
    ...document,
    invoiceNumber: '270063',
    supplyDate: '2027-05-11',
    vatCurrency: 'CZK',
    exchangeRate: '0.07',
    vatNote: 'Scheme 7.',
  };

  expect(fillLines(invoice)).toStrictEqual(
    [
      ['Invoice', '#', '270063', 'Order number: 3140063'],
      ['Supplier:', 'Kettle &amp; Fern', '14 Example Street', 'Company no.:', '00000014', 'Tax no.:', 'XX00000014'],
      ['Member 14', 'Date of issue: 2027.05.24', 'Date of supply: 2027.05.11'],
      parties,
      ['__', ':3 /', 'Shelf C', '/ Casey Example', 'BIKE-7 /', '3140 063'],
      tableHeader,
      rows,
      ['VAT summary in Kč', 'VAT rate', 'Net', 'VAT', 'Total price', '0 %', '713,65 Kč', '0,00 Kč', '713,65 Kč'],
      ['Scheme 7.', 'Total price without VAT', '10 195,00', 'Ft'],
      ['Paid in advance', '-10 195,00 Ft', 'Amount to pay', '0,00 Ft'],
      ['Exchange rate on 2027.05.11:', '0.070000 Kč / 1 Ft'],
      bottom,
    ].flat(),
  );
});

it('prints an order without what belongs to an invoice', () => {
  expect(fillLines({ ...document, settings: { kind: 'order' } })).toStrictEqual(
    [
      ['Order', '#', '3140063'],
      ['Supplier:', 'Kettle &amp; Fern', '14 Example Street', 'Company no.:', '00000014', 'Tax no.:', 'XX00000014'],
      ['Member 14', 'Date of issue: 2027.05.24'],
      parties,
      ['__', ':3 /', 'Shelf C', '/ Casey Example', 'BIKE-7 / 3140063'],
      tableHeader,
      rows,
      ['Total price without VAT', '10 195,00', 'Ft'],
      bottom,
    ].flat(),
  );
});

it('drops blank fields, but not the labels that the original always has', () => {
  const blank = {
    sellerName: ' ',
    sellerRegistration: ' ',
    buyerName: ' ',
    recipientName: ' ',
    shareNote: ' ',
    shareTag: ' ',
  };
  const others = {
    packingCode: ' ',
    carrierCode: ' ',
    shippingMethod: ' ',
    vatNote: ' ',
    email: ' ',
    phone: ' ',
    website: ' ',
  };

  expect(fillLines({ ...minimal, ...blank, ...others })).toStrictEqual(
    [
      ['Invoice', 'Order number:', 'Supplier:', 'Company no.:', 'Tax no.:', 'Date of issue:', 'Date of supply:'],
      ['Buyer:', 'Company no.:', 'Tax no.:', 'Deliver to:', '__', ':0'],
      tableHeader,
      ['VAT summary in Ft', 'VAT rate', 'Net', 'VAT', 'Total price', '0 %', '0,00 Ft', '0,00 Ft', '0,00 Ft'],
      ['Total price without VAT', '0,00', 'Ft', 'Paid in advance', '0,00 Ft', 'Amount to pay', '0,00 Ft', 'Thank you!'],
    ].flat(),
  );
});
