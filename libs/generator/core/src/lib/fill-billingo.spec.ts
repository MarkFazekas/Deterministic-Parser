import { expect, it } from 'vitest';

import { fillDocument } from '../index';

const minimal = { template: 'invoice/billingo/0001', currency: 'HUF' };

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

const tableHeader = ['DESCRIPTION', 'QUANTITY', 'NET UNIT PRICE', 'NET LINE TOTAL', 'VAT', 'GROSS LINE TOTAL'];

it('prints every label and value in reading order', () => {
  const document = {
    ...minimal,
    settings: { electronic: true, paid: true },
    documentNumber: 'RP-2028-316',
    referenceNumber: 'RP-P-57',
    sellerName: 'Riverside Paddles',
    sellerAddress: 'Sample City\n14 Example Street',
    sellerTaxNumber: '00000014-0-00',
    sellerCompanyNumber: '00-00-000014',
    sellerEuVatNumber: 'EX00000014',
    bankAccount: '00000000-00000014',
    iban: 'EX00000000000014',
    bankName: 'Example Bank',
    bankCode: 'EXAMPLE0',
    customerName: 'Casey Example',
    customerAddress: '240 Sample Avenue',
    customerTaxNumber: '00000200-0-00',
    issueDate: '2028-02-09',
    fulfilmentDate: '2028-02-11',
    dueDate: '2028-03-01',
    paymentMethod: 'Bank transfer',
    items: [{ description: 'Kayak paddle', note: 'Ash', quantity: '3', unit: 'pcs', unitCost: '428', vatRate: '20' }],
    comment: 'Paddles float.',
    legalNote: 'Printed with care.',
    serviceNote: 'Example Billing prints it.',
  };

  expect(fillLines(document)).toStrictEqual([
    'Electronic invoice',
    'RP-2028-316',
    'SELLER',
    'Riverside Paddles',
    'Sample City',
    '14 Example Street',
    'VAT ID:',
    '00000014-0-00',
    'COMPANY REGISTRATION NUMBER:',
    '00-00-000014',
    'EU VAT ID:',
    'EX00000014',
    'BANK ACCOUNT NO.:',
    '00000000-00000014',
    'IBAN:',
    'EX00000000000014',
    'BANK:',
    'Example Bank',
    'SWIFT/BIC:',
    'EXAMPLE0',
    'BUYER',
    'Casey Example',
    '240 Sample Avenue',
    'VAT ID:',
    '00000200-0-00',
    'ISSUE DATE:',
    '2028. 02. 09.',
    'FULFILLMENT DATE:',
    '2028. 02. 11.',
    'DUE DATE:',
    '2028. 03. 01.',
    'PAYMENT METHOD:',
    'Bank transfer',
    'TOTAL DUE:',
    '1 541 Ft',
    ...tableHeader,
    '1',
    'Kayak paddle',
    '3 pcs',
    '428 Ft',
    '1 284 Ft',
    '20%',
    '1 540,8 Ft',
    'Ash',
    'NET TOTAL:',
    '1 284 Ft',
    '20% VAT:',
    '257 Ft',
    'TOTAL DUE:',
    '1 541 Ft',
    'COMMENT',
    'Based on proforma RP-P-57',
    'Paddles float.',
    'PAID',
    'Printed with care.',
    'Example Billing prints it.',
  ]);
});

it('drops the labels of blank fields', () => {
  const blank = { sellerName: ' ', sellerTaxNumber: ' ', iban: '\n', customerTaxNumber: ' ', comment: ' ' };

  expect(fillLines({ ...minimal, ...blank })).toStrictEqual([
    'Invoice',
    'SELLER',
    'BUYER',
    'TOTAL DUE:',
    '0 Ft',
    ...tableHeader,
    'NET TOTAL:',
    '0 Ft',
    'TOTAL DUE:',
    '0 Ft',
  ]);
});

it('names the date of a proforma, and prints the VAT ID of the buyer without a label in the earlier design', () => {
  const lines = fillLines({
    ...minimal,
    settings: { kind: 'proforma', design: 'earlier' },
    customerAddress: 'Test Springs',
    customerTaxNumber: '00000200-0-00',
    issueDate: '2028-02-09',
  });

  expect(lines.slice(0, 7)).toStrictEqual([
    'Proforma',
    'SELLER',
    'BUYER',
    'Test Springs',
    '00000200-0-00',
    'PROFORMA DATE:',
    '2028. 02. 09.',
  ]);
});

it('prints the heading of the comment above a stamp without a comment', () => {
  expect(fillLines({ ...minimal, settings: { paid: true } }).slice(-2)).toStrictEqual(['COMMENT', 'PAID']);
});

it('prints the older design in the same order, with a point in the quantity', () => {
  const document = {
    ...minimal,
    template: 'invoice/billingo/0002',
    settings: { kind: 'advance-invoice', electronic: true, paid: true, design: 'earlier' },
    documentNumber: 'RP-2028-436',
    sellerName: 'Riverside Paddles',
    iban: 'EX00000000000014',
    customerName: 'Casey Example',
    customerTaxNumber: '00000200-0-00',
    issueDate: '2028-10-04',
    fulfilmentDate: '2028-10-06',
    dueDate: '2028-10-31',
    paymentMethod: 'Cash',
    items: [{ description: 'Oar', note: 'Spruce', quantity: '2.5', unit: 'm', unitCost: '483.5', vatRate: '20' }],
    comment: 'Wave.',
    legalNote: 'Printed with care.',
    serviceNote: 'Example Billing prints it.',
  };

  expect(fillLines(document)).toStrictEqual([
    'ELECTRONIC ADVANCE INVOICE',
    'RP-2028-436',
    'SELLER',
    'Riverside Paddles',
    'IBAN:',
    'EX00000000000014',
    'BUYER',
    'Casey Example',
    '00000200-0-00',
    'ISSUE DATE:',
    '2028. 10. 04.',
    'FULFILLMENT DATE:',
    '2028. 10. 06.',
    'DUE DATE:',
    '2028. 10. 31.',
    'PAYMENT METHOD:',
    'Cash',
    ...tableHeader,
    'Oar',
    '2.5 m',
    '483,5 Ft',
    '1 209 Ft',
    '20%',
    '1 451 Ft',
    'Spruce',
    'NET TOTAL:',
    '1 209 Ft',
    '20% VAT:',
    '242 Ft',
    'TOTAL DUE:',
    '1 451 Ft',
    'COMMENT',
    'Wave.',
    'PAID',
    'Printed with care.',
    'Example Billing prints it.',
  ]);
});

it('prints the blue design with its own title and label of the date', () => {
  const document = {
    ...minimal,
    template: 'invoice/billingo/0003',
    settings: { kind: 'proforma', paid: true },
    documentNumber: 'RP-P-88',
    sellerName: 'Riverside Paddles',
    iban: 'EX00000000000014',
    customerName: 'Casey Example',
    customerTaxNumber: '00000200-0-00',
    issueDate: '2029-08-14',
    dueDate: '2029-09-11',
    items: [{ description: 'Oar', note: 'Spruce', quantity: '2.5', unit: 'm', unitCost: '483.6', vatRate: '20' }],
    comment: 'Wave.\nTwice.',
    serviceNote: 'Example Billing prints it.',
  };

  expect(fillLines(document)).toStrictEqual([
    'PROFORMA',
    'RP-P-88',
    'SELLER',
    'Riverside Paddles',
    'IBAN:',
    'EX00000000000014',
    'BUYER',
    'Casey Example',
    '00000200-0-00',
    'PROFORMA DATE:',
    '2029. 08. 14.',
    'DUE DATE:',
    '2029. 09. 11.',
    ...tableHeader,
    'Oar',
    '2.5 m',
    '484 Ft',
    '1 209 Ft',
    '20%',
    '1 451 Ft',
    'Spruce',
    'NET TOTAL:',
    '1 209 Ft',
    '20% VAT:',
    '242 Ft',
    'TOTAL DUE:',
    '1 451 Ft',
    'COMMENT',
    'Wave.',
    'Twice.',
    'PAID',
    'Example Billing prints it.',
  ]);
});
