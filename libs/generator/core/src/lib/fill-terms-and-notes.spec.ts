import { describe, expect, it } from 'vitest';

import { fillDocument } from '../index';

const minimal = { template: 'invoice/terms-and-notes/0001', currency: 'USD' };

/** The lines of text that a reader sees; the ampersand is the only escaped character in these tests. */
function fillLines(document: object): string[] {
  const outcome = fillDocument(document);
  const html = outcome.ok ? outcome.html : JSON.stringify(outcome.problems);
  return html
    .slice(html.indexOf('<body>'))
    .replaceAll('&amp;', '&')
    .split(/[<\n]/)
    .map((line) => line.slice(line.indexOf('>') + 1).trim())
    .filter((line) => line !== '');
}

const tableHeader = ['ITEM NAME', 'PRICE', 'QTY', 'SUBTOTAL'];

describe('a filled Terms and Notes receipt', () => {
  it('prints every label and value in reading order', () => {
    const document = {
      ...minimal,
      sellerName: 'Brightwater Art School',
      sellerPhone: '(555) 010-0142',
      sellerAddress: '14 Example Street\nSampleland',
      sellerWebsite: 'https://brightwater.example.com',
      customerName: 'Casey Example',
      customerPhone: '(555) 010-0177',
      customerEmail: 'casey@example.com',
      customerAddress: 'Exampleland',
      receiptNumber: 'RCT-20417',
      paidDate: '2027-03-09',
      items: [
        { description: 'Pottery at Home', unitCost: '40', quantity: '2' },
        { description: 'Workbook', unitCost: '10', quantity: '1' },
      ],
      discount: '5',
      terms: 'Paid by card.\nThank you.',
    };

    expect(fillLines(document)).toStrictEqual([
      'RECEIPT',
      'Brightwater Art School',
      '(555) 010-0142',
      '14 Example Street',
      'Sampleland',
      'https://brightwater.example.com',
      'Billed to',
      'Casey Example',
      '(555) 010-0177',
      'casey@example.com',
      'Exampleland',
      'Receipt No',
      'RCT-20417',
      'Date Paid',
      'March 9, 2027',
      ...tableHeader,
      'Pottery at Home',
      '$40.00',
      '2',
      '$80.00',
      'Workbook',
      '$10.00',
      '1',
      '$10.00',
      'Subtotal',
      '$90.00',
      'Discount',
      '-$5.00',
      'Total (USD)',
      '$85.00',
      'Amount Paid (USD)',
      '$85.00',
      'Terms & Notes',
      'Paid by card.',
      'Thank you.',
    ]);
  });

  it('drops the labels of blank fields, and the total if the setting says so', () => {
    const blank = { customerName: ' ', customerEmail: '\n', receiptNumber: ' ', terms: '\n' };

    expect(fillLines({ ...minimal, ...blank, settings: { showTotal: false } })).toStrictEqual([
      'RECEIPT',
      ...tableHeader,
      'Subtotal',
      '$0.00',
      'Amount Paid (USD)',
      '$0.00',
    ]);
  });
});
