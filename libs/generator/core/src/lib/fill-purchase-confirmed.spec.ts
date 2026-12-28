import { expect, it } from 'vitest';

import { fillDocument } from '../index';

const minimal = { template: 'invoice/purchase-confirmed/0001', currency: 'USD' };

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
    sellerEmail: 'hello@brightwater.example.com',
    sellerAddress: 'Brightwater Widgets LLC\n14 Example Street',
    sellerTaxNumber: 'EX000000014',
    customerName: 'Casey Example',
    customerEmail: 'casey@example.com',
    customerAddress: '200 Sample Avenue\nSample City, EX, 00000',
    purchaseDate: '2027-03-09',
    invoiceNumber: '20417',
    transactionNumber: 'TX-20417',
    paymentMethod: 'PayPal',
    productName: 'Watercolour Basics',
    price: '64',
    couponCode: 'WELCOME',
    couponDuration: 'once',
    discountRate: '20',
    taxRate: '10',
  };

  expect(fillLines(document)).toStrictEqual([
    'Brightwater Art School',
    'hello@brightwater.example.com',
    'Brightwater Widgets LLC',
    '14 Example Street',
    'Tax #: EX000000014',
    'Your purchase is confirmed',
    'Amount paid',
    '$56.32 USD',
    'Purchased By',
    'Casey Example',
    'casey@example.com',
    '200 Sample Avenue',
    'Sample City, EX, 00000',
    'Date',
    'Mar 9, 2027',
    'Invoice #',
    '20417',
    'Transaction no.',
    'TX-20417',
    'Payment method',
    'PayPal',
    'Watercolour Basics',
    '$64.00',
    'Subtotal',
    '$64.00',
    'Coupon: WELCOME',
    '(20% off once)',
    '-$12.80',
    'Sales tax (10.0%)',
    '$5.12',
    'Total paid',
    '$56.32',
  ]);
});

it('drops the labels of blank fields', () => {
  const blank = { customerName: ' ', invoiceNumber: '\n', transactionNumber: ' ', paymentMethod: ' ', sellerName: ' ' };

  expect(fillLines({ ...minimal, ...blank })).toStrictEqual([
    'Your purchase is confirmed',
    'Amount paid',
    '$0.00 USD',
    '$0.00',
    'Subtotal',
    '$0.00',
    'Total paid',
    '$0.00',
  ]);
});
