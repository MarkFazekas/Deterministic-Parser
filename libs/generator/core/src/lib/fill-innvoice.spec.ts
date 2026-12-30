import { expect, it } from 'vitest';

import { fillDocument } from '../index';

const minimal = { template: 'invoice/innvoice/0001', currency: 'HUF' };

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
  ['Description', 'Quantity', 'Unit', 'Unit price', 'Net', 'value'],
  ['VAT', 'VAT', 'value', 'Gross', 'value'],
].flat();
const summaryHeader = ['VAT', 'Net value', 'VAT value', 'Gross value'];

it('prints every label and value in reading order', () => {
  const document = {
    ...minimal,
    settings: { kind: 'invoice', paid: true },
    documentNumber: '2027/63',
    proformaNumber: '630014',
    sellerName: 'Kite & Line',
    sellerAddress: '63 Example Street',
    sellerTaxNumber: '00000063-0-00',
    sellerEuVatNumber: 'XX00000063',
    bankAccount: 'XX00 0063',
    customerName: 'Casey Example',
    customerAddress: '35 Placeholder Lane',
    customerTaxNumber: '00000350-0-00',
    paymentMethod: 'card',
    issueDate: '2027-05-24',
    fulfilmentDate: '2027-05-06',
    dueDate: '2027-06-07',
    items: [
      {
        description: 'Reel',
        note: 'Oak',
        quantity: '2',
        unit: 'pcs',
        unitCost: '735.5',
        vatCode: 'KTX',
        vatCodeName: 'Free',
      },
      { description: 'Line', unitCost: '660', vatRate: '20' },
    ],
    note: 'Dry it.',
    softwareNote: 'Example Billing',
  };

  expect(fillLines(document)).toStrictEqual(
    [
      ['ELECTRONIC', 'INVOICE', 'Number', '2027/63'],
      ['Kite &amp; Line', '63 Example Street', 'Tax number: 00000063-0-00', 'EU tax number: XX00000063'],
      ['Bank account number: XX00 0063', 'Casey Example', '35 Placeholder Lane', 'Tax number: 00000350-0-00'],
      ['Payment method', 'card', 'Invoice date', '2027.05.24.', 'Date of supply', '2027.05.06.'],
      ['Payment due', '2027.06.07.'],
      itemHeader,
      ['Reel', 'Oak', '2', 'pcs', '735,50', '1 471', '0% - KTX', '0', '1 471'],
      ['Line', '1', '660,00', '660', '20 %', '132', '792'],
      summaryHeader,
      ['20 %', '660 Ft', '132 Ft', '792 Ft', '0% - KTX', '1 471 Ft', '0 Ft', '1 471 Ft'],
      ['Total', '2 131 Ft', '132 Ft', '2 263 Ft'],
      ['Payable', '2 263 Ft', 'two thousand two hundred sixty-three'],
      ['0% - KTX: Free', 'Issued on the basis of proforma 630014.', 'Dry it.', 'PAID!'],
      ['Example Billing', '2027/63'],
    ].flat(),
  );
});

it('drops the labels of blank fields, and that of the date of supply in a proforma', () => {
  const blank = { sellerTaxNumber: ' ', sellerEuVatNumber: ' ', bankAccount: '\n', customerTaxNumber: ' ', note: ' ' };

  expect(fillLines({ ...minimal, ...blank, settings: { kind: 'proforma' } })).toStrictEqual(
    [
      ['PROFORMA', 'INVOICE', 'Number', 'Payment method', 'Invoice date', 'Payment due'],
      itemHeader,
      summaryHeader,
      ['Total', '0 Ft', '0 Ft', '0 Ft', 'Payable', '0 Ft', 'zero'],
    ].flat(),
  );
});
