import { expect, it } from 'vitest';

import { fillDocument } from '../index';

const minimal = { template: 'invoice/rounded-table/0001', currency: 'EUR' };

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

const tableHeader = ['Product', 'Qty', 'Price', 'VAT', 'Total'];

it('prints every label and value in reading order', () => {
  const document = {
    ...minimal,
    settings: { invoiceKind: 'credit-invoice' },
    customerName: 'Northfield Ltd.',
    customerAddress: 'Casey Example\n240 Sample Avenue',
    customerEmail: 'casey@example.com',
    customerPhone: '+000000000200',
    recipientName: 'Jamie Example',
    recipientAddress: '7 Placeholder Lane',
    recipientEmail: 'jamie@example.com',
    recipientPhone: '+000000000300',
    orderNumber: 'W-20417',
    invoiceNumber: 'BW-270431',
    issueDate: '2027-03-09',
    orderDate: '2027-01-26',
    paymentMethod: 'PayPal',
    shippingMethod: 'parcel service',
    originalInvoiceNumber: 'BW-270398',
    items: [{ description: 'Oak bench', quantity: '2', unitCost: '40' }],
    taxRate: '25',
    sellerName: 'Brightwater Garden Goods',
    sellerAddress: '14 Example Street',
    sellerWebsite: 'www.brightwater.example.com',
    sellerEmail: 'info@brightwater.example.com',
    sellerNumbers: 'Bank code: TESTGB00',
  };

  expect(fillLines(document)).toStrictEqual([
    'Credit invoice',
    'Northfield Ltd.',
    'Casey Example',
    '240 Sample Avenue',
    'casey@example.com',
    '+000000000200',
    'Ship to',
    'Jamie Example',
    '7 Placeholder Lane',
    'jamie@example.com',
    '+000000000300',
    'Order number: W-20417',
    'Invoice number: BW-270431',
    'Invoice date: March 9 2027',
    'Order date: January 26 2027',
    'Payment Method: PayPal',
    'Shipping method: parcel service',
    'Credit invoice for:',
    'BW-270398',
    ...tableHeader,
    'Oak bench',
    '2',
    '€-',
    '40.00',
    '€-',
    '20.00',
    '€-',
    '100.00',
    'Total excl. VAT',
    '€-80.00',
    'VAT 25%',
    '€-20.00',
    'Total incl. VAT',
    '€-100.00',
    'Brightwater Garden Goods',
    '14 Example Street',
    'www.brightwater.example.com',
    'info@brightwater.example.com',
    'Bank code: TESTGB00',
  ]);
});

it('drops the labels of blank fields', () => {
  const blank = { customerName: ' ', recipientName: ' ', recipientAddress: '\n', orderNumber: ' ', sellerNumbers: ' ' };

  expect(fillLines({ ...minimal, ...blank })).toStrictEqual([
    'Invoice',
    ...tableHeader,
    'Total excl. VAT',
    '€0',
    'VAT 0%',
    '€0',
    'Total incl. VAT',
    '€0',
  ]);
});
