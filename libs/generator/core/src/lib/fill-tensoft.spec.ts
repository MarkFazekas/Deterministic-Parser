import { expect, it } from 'vitest';

import { fillDocument } from '../index';

const minimal = { template: 'invoice/tensoft/0001', currency: 'HUF' };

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

const itemHeader = [
  ['Product / Service description', 'Quantity', 'Unit', 'Net unit price', 'Net value'],
  ['VAT rate', 'VAT value', 'Gross value'],
].flat();

it('prints every label and value in reading order', () => {
  const document = {
    ...minimal,
    documentNumber: '63/2027',
    sellerName: 'Oar & Line',
    sellerAddress: '63 Example Street',
    sellerTaxNumber: '00000063-0-00',
    sellerPhone: '+00 555 0163',
    bankAccount: '0063',
    iban: 'XX00-0063',
    sellerEmail: 'boats@example.com',
    sellerWebsite: 'boats.example.com',
    customerName: 'Casey Example',
    customerNumber: '630',
    customerAddress: '35 Placeholder Lane',
    customerTaxNumber: '00000350-0-00',
    paymentMethod: 'Card',
    fulfilmentDate: '2027-05-06',
    dueDate: '2027-06-07',
    issueDate: '2027-05-24',
    accountingDate: '2027-05-11',
    items: [
      { description: 'Oar', identifier: 'OAR-014', quantity: '2', unit: 'pcs', unitCost: '735.5', vatRate: '5' },
      { description: 'Line', unitCost: '660', vatRate: '20' },
    ],
    note: 'Dry it.',
    softwareNote: 'Example Billing',
  };

  expect(fillLines(document)).toStrictEqual(
    [
      ['INVOICE', 'Supplier:', 'Oar &amp; Line', '63 Example Street', 'Tax number: 00000063-0-00'],
      ['Phone number: +00 555 0163', 'Bank account number: 0063', 'IBAN number: XX00-0063'],
      ['E-mail: boats@example.com', 'Web: boats.example.com'],
      ['Customer:', 'Casey Example  (630)', '35 Placeholder Lane', 'Tax number: 00000350-0-00'],
      ['Payment method', 'Card', 'Supply date', '2027.05.06', 'Invoice due', '2027.06.07'],
      ['Invoice date', '2027.05.24', 'Accounting supply date', '2027.05.11', 'Invoice number', '63/2027'],
      itemHeader,
      ['Oar', 'Identifier: OAR-014', '2.00', 'pcs', '735.50', '1,471.00', '5%', '73.55', '1,544.55'],
      ['Line', '1.00', '660.00', '660.00', '20%', '132.00', '792.00'],
      ['Sum/Total:', '660.00', '20%', '132.00', '792.00'],
      ['Sum/Total:', '1,471.00', '5%', '73.55', '1,544.55'],
      ['Net invoice value:', '2,131.00', 'VAT value:', '205.55', 'Gross invoice value:', '2,336.55'],
      ['Payable:', '2,336.55 Ft', 'Dry it.', 'Example Billing'],
    ].flat(),
  );
});

it('drops the labels of blank fields, but not those of the cells', () => {
  const blank = {
    sellerTaxNumber: ' ',
    sellerPhone: ' ',
    bankAccount: '\n',
    iban: ' ',
    sellerEmail: ' ',
    sellerWebsite: ' ',
    customerNumber: ' ',
    customerTaxNumber: ' ',
    items: [{ identifier: ' ' }],
    note: ' ',
  };

  expect(fillLines({ ...minimal, ...blank })).toStrictEqual(
    [
      ['INVOICE', 'Supplier:', 'Customer:', 'Payment method', 'Supply date', 'Invoice due', 'Invoice date'],
      ['Accounting supply date', 'Invoice number'],
      itemHeader,
      ['1.00', '0.00', '0.00', '0%', '0.00', '0.00', 'Sum/Total:', '0.00', '0%', '0.00', '0.00'],
      ['Net invoice value:', '0.00', 'VAT value:', '0.00', 'Gross invoice value:', '0.00', 'Payable:', '0.00 Ft'],
    ].flat(),
  );
});
