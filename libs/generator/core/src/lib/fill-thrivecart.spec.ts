import { expect, it } from 'vitest';

import { fillDocument } from '../index';

const minimal = { template: 'invoice/thrivecart/0001', currency: 'USD' };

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

const end = [
  'Click here to manage your billing details and view purchase history',
  'Your order was processed by ThriveCart. Copyright © 2023+ All rights reserved.',
];

it('prints every label and value in reading order', () => {
  const document = {
    ...minimal,
    issueDate: '2027-03-09',
    invoiceNumber: '000020417',
    sellerName: 'Brightwater Art School',
    sellerAddress: '14 Example Street\nSampleland',
    customerName: 'Casey Example',
    customerAddress: '200 Sample Avenue\nTest Springs',
    paymentMethod: 'credit card',
    items: [
      { description: 'Pottery', note: 'One-time payment', price: '64' },
      { description: 'Membership', price: '0', laterPayment: 'Monthly payments', laterPrice: '18.50' },
    ],
    taxRate: '10',
    supportContact: 'help@brightwater.example.com',
  };

  expect(fillLines(document)).toStrictEqual([
    'March 9th 2027',
    'Company info',
    'Brightwater Art School',
    '14 Example Street',
    'Sampleland',
    'Invoice 000020417',
    'Billing info',
    'Casey Example',
    '200 Sample Avenue',
    'Test Springs',
    'Total (USD)',
    '$70.40',
    'Paid via credit card',
    'Description',
    'Total',
    'Pottery',
    'One-time payment',
    '$64.00',
    'Membership',
    '$0.00',
    'Monthly payments',
    '$18.50',
    'Subtotal:',
    '$64.00',
    'Sales tax (10%):',
    '$6.40',
    'Total:',
    '$70.40',
    'Contact support:',
    'help@brightwater.example.com',
    ...end,
  ]);
});

it('drops the labels of blank fields', () => {
  const blank = { sellerName: ' ', customerAddress: '\n', paymentMethod: ' ', supportContact: ' ' };

  expect(fillLines({ ...minimal, ...blank })).toStrictEqual([
    'Invoice',
    'Total (USD)',
    '$0.00',
    'Description',
    'Total',
    'Total:',
    '$0.00',
    ...end,
  ]);
});
