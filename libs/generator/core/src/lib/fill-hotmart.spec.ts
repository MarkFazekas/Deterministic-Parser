import { describe, expect, it } from 'vitest';

import { fillDocument } from '../index';

const minimal = { template: 'invoice/hotmart/0001', currency: 'EUR' };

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

const tableHeader = ['#', 'Item', 'Quantity', 'Unit Price', 'Total'];

describe('a filled Hotmart invoice', () => {
  it('prints every label and value in reading order', () => {
    const document = {
      ...minimal,
      sellerName: 'Brightwater Courses Ltd',
      sellerAddress: '14 Example Street\nSampleland',
      sellerVatNumber: 'EX0000000XX',
      invoiceNumber: 'INV-1',
      transactionNumber: 'TX-1',
      statementDescriptor: 'BRIGHTWATER',
      purchaseDate: '2027-03-14',
      issueDate: '2027-03-15',
      clientName: 'Northfield Test Industries Inc.',
      clientAddress: '200 Sample Avenue\nExampleland',
      clientEmail: 'ap@northfield.example.com',
      clientVatNumber: 'EX 00000000',
      items: [
        { description: 'Course\nOnline lessons', unitCost: '50', quantity: '2' },
        { description: 'Workbook', unitCost: '10', quantity: '1' },
      ],
      taxRate: '20',
      installmentFee: '3',
      taxNote: 'Reverse charge',
      helpWebsite: 'help.brightwater.example.com',
    };

    expect(fillLines(document)).toStrictEqual([
      'Brightwater Courses Ltd',
      '14 Example Street',
      'Sampleland',
      'VAT# EX0000000XX',
      'Invoice',
      'Invoice #',
      'INV-1',
      'Transaction #',
      'TX-1',
      'Statement Descriptor',
      'BRIGHTWATER',
      'Purchase date',
      '14/03/2027',
      'Issue Date',
      '15/03/2027',
      'Bill To',
      'Northfield Test Industries Inc.',
      '200 Sample Avenue',
      'Exampleland',
      'E-Mail: ap@northfield.example.com',
      'VAT EX 00000000',
      ...tableHeader,
      '1',
      'Course',
      'Online lessons',
      '2',
      '€ 50.00',
      '€ 100.00',
      '2',
      'Workbook',
      '1',
      '€ 10.00',
      '€ 10.00',
      'Subtotal',
      '€ 110.00',
      'VAT Total  (20.00%) *',
      '€ 22.00',
      'Installment fee',
      '€ 3.00',
      'Amount is paid in full',
      '€ 135.00',
      '* Reverse charge',
      'If you have any questions, access our Help Center',
      'help.brightwater.example.com',
    ]);
  });

  it('drops the labels of blank fields, and the asterisk without a note', () => {
    const zero = '€ 0.00';

    expect(fillLines({ ...minimal, transactionNumber: ' ', taxNote: '\n', helpWebsite: ' ' })).toStrictEqual([
      'Invoice',
      'Invoice #',
      'Bill To',
      ...tableHeader,
      'Subtotal',
      zero,
      'VAT Total  (0.00%)',
      zero,
      'Installment fee',
      zero,
      'Amount is paid in full',
      zero,
    ]);
  });
});
