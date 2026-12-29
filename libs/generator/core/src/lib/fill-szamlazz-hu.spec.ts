import { expect, it } from 'vitest';

import { fillDocument } from '../index';

const minimal = { template: 'invoice/szamlazz-hu/0001', currency: 'HUF' };

/** The lines of text that a reader sees, without the hidden copy of the contact lines, which only keeps their space. */
function fillLines(document: object): string[] {
  const outcome = fillDocument(document);
  const html = outcome.ok ? outcome.html : JSON.stringify(outcome.problems);
  return html
    .slice(html.indexOf('<body>'))
    .replace(/<tfoot>.*<\/tfoot>/s, '')
    .split(/[<\n]/)
    .map((line) => line.slice(line.indexOf('>') + 1).trim())
    .filter((line) => line !== '');
}

it('prints every label and value in reading order', () => {
  const document = {
    ...minimal,
    settings: { electronic: true },
    sellerName: 'Brightwater Garden Goods',
    sellerAddress: '00014 Sample City\n14 Example Street',
    sellerTaxNumber: '00000014-0-00',
    sellerMailingAddress: 'Mailbox 14',
    sellerPhone: '+000000000014',
    bankName: 'Example Bank',
    bankAccount: 'EX00 0014',
    documentNumber: 'BW-2027-417',
    customerName: 'Casey Example',
    customerAddress: '240 Sample Avenue',
    customerTaxNumber: '00000200-0-00',
    paymentMethod: 'bank transfer',
    orderNumber: 'W-20417',
    fulfilmentDate: '2027-03-09',
    issueDate: '2027-03-11',
    dueDate: '2027-03-30',
    items: [{ description: 'Garden bench', note: 'Oiled', quantity: '2', unit: 'pcs', unitCost: '735', vatRate: '20' }],
    comment: 'The gate squeaks.\nPlease ring twice.',
    serviceNote: 'Example Billing lives in Sample City.',
  };

  expect(fillLines(document)).toStrictEqual([
    'B',
    'Brightwater Garden Goods',
    '00014 Sample City',
    '14 Example Street',
    'Tax number:',
    '00000014-0-00',
    'Bank name:',
    'Example Bank',
    'Account number:',
    'EX00 0014',
    'ELECTRONIC INVOICE',
    'This is an electronic invoice.',
    'Number: BW-2027-417',
    'BUYER:',
    'Casey Example',
    '240 Sample Avenue',
    'Tax number:',
    '00000200-0-00',
    'Payment method:',
    'bank transfer',
    'Order number:',
    'W-20417',
    'Date of supply:',
    '2027.03.09.',
    'Date of issue:',
    '2027.03.11.',
    'Payment due:',
    '2027.03.30.',
    'Description',
    'Qty.',
    'Unit price',
    'Net price',
    'VAT',
    'VAT value',
    'Gross price',
    'Garden bench',
    '2 pcs',
    '735',
    '1 470',
    '20%',
    '294',
    '1 764',
    'Oiled',
    'Total:',
    '1 470',
    '294',
    '1 764',
    'VAT 20 %:',
    '294',
    'Total:',
    '1 764 Ft',
    'The gate squeaks.',
    'Please ring twice.',
    'Mail to: Mailbox 14',
    'Phone: +000000000014',
    'Example Billing lives in Sample City.',
  ]);
});

it('drops the labels of blank fields, and prints the phone number at the top without a mailing address', () => {
  const blank = { sellerName: ' ', sellerMailingAddress: ' ', bankName: ' ', bankAccount: '\n', documentNumber: ' ' };

  expect(fillLines({ ...minimal, ...blank, sellerPhone: '+000000000014' })).toStrictEqual([
    'Phone: +000000000014',
    'INVOICE',
    'BUYER:',
    'Description',
    'Qty.',
    'Unit price',
    'Net price',
    'VAT',
    'VAT value',
    'Gross price',
    'Total:',
    '0',
    '0',
    '0',
    'Total:',
    '0 Ft',
    'The invoice is valid without signature and stamp!',
  ]);
});

it('prints the block of the service in the earlier design', () => {
  const document = {
    ...minimal,
    settings: { kind: 'proforma', design: 'earlier' },
    serviceName: 'EXAMPLE BILL',
    serviceSlogan: 'UPHILL ALL THE WAY',
    serviceNote: 'Example Billing lives in Sample City.',
  };

  expect(fillLines(document).slice(-4)).toStrictEqual([
    'The proforma is valid without signature and stamp!',
    'EXAMPLE BILL',
    'UPHILL ALL THE WAY',
    'Example Billing lives in Sample City.',
  ]);
});
