import { expect, it } from 'vitest';

import { fillDocument } from '../index';

const minimal = { template: 'invoice/woocommerce/0001', currency: 'USD' };

/** The lines of text that a reader sees; the values in these tests need no unescaping. */
function fillLines(document: object): string[] {
  const outcome = fillDocument(document);
  const html = outcome.ok ? outcome.html : JSON.stringify(outcome.problems);
  return html
    .slice(html.indexOf('<body>'))
    .split(/[<\n]/)
    .map((line) => line.slice(line.indexOf('>') + 1).trim())
    .filter((line) => line !== '');
}

it('prints every label and value in reading order', () => {
  const document = {
    ...minimal,
    sellerName: 'Brightwater Art School',
    sellerAddress: '14 Example Street\nVAT: EX000000014',
    customerName: 'Casey Example',
    customerAddress: '200 Sample Avenue\nTest Springs',
    customerTaxNumber: 'EX000000200',
    customerCountry: 'Sampleland',
    customerEmail: 'casey@example.com',
    invoiceNumber: 'BW202700417',
    issueDate: '2027-03-09',
    orderNumber: '20417',
    orderDate: '2027-03-08',
    paymentMethod: 'Credit card',
    items: [
      { description: 'Pottery', price: '73' },
      { description: 'Brushes', quantity: '3', price: '18.50' },
    ],
    footerHeading: 'Bank Details',
    footerText: 'BIC: TESTGB00',
  };

  expect(fillLines(document)).toStrictEqual([
    'Brightwater Art School',
    '14 Example Street',
    'VAT: EX000000014',
    'INVOICE',
    'Casey Example',
    '200 Sample Avenue',
    'Test Springs',
    'Tax Number: EX000000200',
    'Sampleland',
    'casey@example.com',
    'Invoice Number:',
    'BW202700417',
    'Invoice Date:',
    'March 9, 2027',
    'Order Number:',
    '20417',
    'Order Date:',
    'March 8, 2027',
    'Payment Method:',
    'Credit card',
    'Product',
    'Quantity',
    'Price',
    'Pottery',
    '1',
    '73.00 $',
    'Brushes',
    '3',
    '18.50 $',
    'Subtotal',
    '91.50 $',
    'Total',
    '91.50 $',
    'Bank Details',
    'BIC: TESTGB00',
  ]);
});

it('drops the labels of blank fields', () => {
  const blank = { sellerName: ' ', customerTaxNumber: ' ', invoiceNumber: '\n', paymentMethod: ' ', footerText: ' ' };

  expect(fillLines({ ...minimal, ...blank })).toStrictEqual([
    'INVOICE',
    'Product',
    'Quantity',
    'Price',
    'Subtotal',
    '0.00 $',
    'Total',
    '0.00 $',
  ]);
});
