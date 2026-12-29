import { describe, expect, it } from 'vitest';

import { fillDocument } from '../index';

const minimal = { template: 'invoice/linkedin/0001', currency: 'EUR' };

/** The lines of text that a reader sees, without the hidden copy that keeps the space of the footer free. */
function fillLines(document: object): string[] {
  const outcome = fillDocument(document);
  const html = outcome.ok ? outcome.html : JSON.stringify(outcome.problems);
  return html
    .slice(html.indexOf('<body>'))
    .replace(/<tfoot>.*?<\/tfoot>/s, '')
    .replaceAll('&amp;', '&')
    .split(/[<\n]/)
    .map((line) => line.slice(line.indexOf('>') + 1).trim())
    .filter((line) => line !== '');
}

const tableHeader = ['Item', 'Description', 'Rate', 'Quantity', 'Price'];

describe('a filled LinkedIn invoice', () => {
  it('prints every label and value in reading order', () => {
    const document = {
      ...minimal,
      sellerName: 'Brightwater Networks Ltd.',
      sellerAddress: '14 Example Street, Sampleland',
      sellerTaxId: 'EX000000014',
      effectiveDate: '2027-03-09',
      transactionId: 'P0000020417',
      invoiceNumber: '400000020417',
      customerEmail: 'casey@example.com',
      transactionDate: '2027-03-17',
      billingFrequency: 'Quarterly',
      paymentMethod: 'VISA ****0000',
      customerName: 'Casey Example',
      customerLocation: '00200, Exampleland',
      customerTaxId: 'EX000000200',
      customerDetails: 'Northfield Test Industries Inc.',
      items: [{ description: 'Design Library\nMarch 9 to June 8', unitCost: '64', quantity: '1' }],
      discountDescription: 'Welcome discount',
      discount: '12.80',
      renewalNote: 'It goes on until you end it on the [billing page].',
      helpNote: 'Write to our [support team].',
    };

    expect(fillLines(document)).toStrictEqual([
      'Tax Invoice from Brightwater Networks Ltd.',
      'Effective Date',
      '3/9/2027',
      'Transaction ID',
      'P0000020417',
      'Invoice Number',
      '400000020417',
      'Purchaser Email',
      'casey@example.com',
      'Amount',
      'EUR51.20',
      'Transaction Date',
      '3/17/2027',
      'Billing Frequency',
      'Quarterly',
      'Payment Method',
      'VISA ****0000',
      'Billed To',
      'Casey Example',
      '00200, Exampleland',
      'Customer Tax ID',
      'VAT: EX000000200',
      'Northfield Test Industries Inc.',
      'Summary',
      ...tableHeader,
      '1',
      'Design Library',
      'March 9 to June 8',
      'EUR64.00',
      '1',
      'EUR64.00',
      '2',
      'Welcome discount',
      '-',
      '-',
      '-EUR12.80',
      'Subtotal',
      ':',
      'EUR51.20',
      'VAT',
      ':',
      '0%',
      'EUR0.00',
      'Total',
      ':',
      'EUR51.20',
      'Payment',
      ':',
      'EUR51.20',
      'Balance',
      ':',
      'EUR0.00',
      'It goes on until you end it on the',
      'billing page',
      '.',
      'Prices are subject to change.',
      expect.stringMatching(/^You may be required to account for VAT under the reverse charge procedure/),
      'Write to our',
      'support team',
      '.',
      'Brightwater Networks Ltd.,',
      '14 Example Street, Sampleland',
      'VAT: EX000000014',
    ]);
  });

  it('drops the labels of blank fields, and the notes that do not apply', () => {
    const blank = { sellerName: ' ', transactionId: '\n', customerName: ' ', customerDetails: '\n', taxRate: '20' };

    expect(fillLines({ ...minimal, ...blank, renewalNote: ' ' })).toStrictEqual([
      'Tax Invoice',
      'Amount',
      'EUR0.00',
      'Summary',
      ...tableHeader,
      'Subtotal',
      ':',
      'EUR0.00',
      'VAT',
      ':',
      '20%',
      'EUR0.00',
      'Total',
      ':',
      'EUR0.00',
      'Payment',
      ':',
      'EUR0.00',
      'Balance',
      ':',
      'EUR0.00',
      'Prices are subject to change.',
    ]);
  });
});
