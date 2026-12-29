import { expect, it } from 'vitest';

import { fillDocument } from '../index';

const minimal = { template: 'invoice/billsoft/0001', currency: 'HUF' };

/** The lines of text that a reader sees, without the hidden text that keeps the space of the footer free. */
function fillLines(document: object): string[] {
  const outcome = fillDocument(document);
  const html = outcome.ok ? outcome.html : JSON.stringify(outcome.problems);
  return html
    .slice(html.indexOf('<body>'))
    .replaceAll(/<div class="space".*?<\/tfoot>/gs, '')
    .split(/[<\n]/)
    .map((line) => line.slice(line.indexOf('>') + 1).trim())
    .filter((line) => line !== '');
}

const itemHeader = ['Quantity', 'Disc. %', 'Unit price', 'Net', 'VAT %', 'VAT', 'Gross'];
const summaryHeader = ['VAT %', 'Net', 'VAT', 'Gross'];

it('prints every label and value in reading order, first as the original and then as the copy', () => {
  const document = {
    ...minimal,
    documentNumber: 'TCW-63',
    proformaNumber: 'P-35',
    sellerName: 'Tick & Tock',
    sellerAddress: '63 Example Street',
    sellerTaxNumber: '00000063-0-00',
    bankAccount: '0063 (Example Bank)',
    sellerEmail: 'clocks@example.com',
    customerName: 'Casey Example',
    customerAddress: '35 Placeholder Lane',
    customerTaxNumber: '00000350-0-00',
    paymentMethod: 'Card',
    issueDate: '2027-05-24',
    fulfilmentDate: '2027-05-06',
    dueDate: '2027-06-07',
    items: [
      {
        description: 'Dial',
        classification: '00.14',
        note: 'Free of tax.',
        quantity: '2',
        unit: 'pcs',
        unitCost: '735.5',
        vatCode: 'NTR',
        vatCodeName: 'No tax on repairs',
      },
      { description: 'Key', unitCost: '640', discountRate: '25', vatRate: '20' },
    ],
    softwareNote: 'Example Billing',
    complianceNote: 'Fictional',
  };
  const page = [
    ['Document issuer', 'Tick &amp; Tock', '63 Example Street', 'Tax number: 00000063-0-00'],
    ['Bank account number: 0063 (Example Bank)', 'E-mail: clocks@example.com'],
    ['Customer', 'Casey Example', '35 Placeholder Lane', 'Tax number: 00000350-0-00'],
    ['Payment method', 'Card', 'Issued', '2027-05-24', 'Supplied', '2027-05-06', 'Due date', '2027-06-07'],
    ['NUMBER', 'TCW-63'],
    itemHeader,
    ['Dial (Goods / service: 00.14)', 'Free of tax.'],
    ['2.00 pcs', '0 %', '735.50', '1 471', 'NTR', '0', '1 471 Ft'],
    ['Key', '1.00', '25 %', '640.00', '480', '20 %', '96', '576 Ft'],
    summaryHeader,
    ['20 %', '480', '96', '576 Ft', 'NTR (No tax on repairs)', '1 471', '0', '1 471 Ft'],
    ['Total', '1 951', '96', '2 047 Ft'],
    ['Total amount payable: 2 047 Ft', 'say Two thousand forty-seven 00/100'],
    ['Based on proforma', 'P-35', '.', 'This invoice needs no payment!'],
  ].flat();

  expect(fillLines(document)).toStrictEqual([
    'Invoice',
    ...page,
    'Invoice',
    'Certified copy, identical to the original in every way',
    ...page,
    'TCW-63',
    'Example Billing',
    'Fictional',
  ]);
});

it('drops the labels of blank fields, but not those of the cells', () => {
  const blank = {
    sellerTaxNumber: ' ',
    bankAccount: '\n',
    sellerEmail: ' ',
    customerTaxNumber: ' ',
    paymentMethod: ' ',
  };

  expect(fillLines({ ...minimal, ...blank, settings: { kind: 'proforma' } })).toStrictEqual(
    [
      ['Proforma', 'Document issuer', 'Customer'],
      ['Payment method', 'Issued', 'Supplied', 'Due date', 'NUMBER'],
      itemHeader,
      summaryHeader,
      ['Total', '0', '0', '0 Ft', 'Total amount payable: 0 Ft', 'say Zero 00/100'],
    ].flat(),
  );
});
