import { expect, it } from 'vitest';

import { fillDocument } from '../index';

const noBreakSpace = '\u{A0}';
const minimal = { template: 'invoice/nav-online/0001', currency: 'HUF' };

/** The lines of text that a reader sees, without the hidden copy of the last line, which only keeps its space. */
function fillLines(document: object): string[] {
  const outcome = fillDocument(document);
  const html = outcome.ok ? outcome.html : JSON.stringify(outcome.problems);
  return html
    .slice(html.indexOf('<body>'))
    .replace(/<tfoot>.*<\/tfoot>/s, '')
    .replaceAll(noBreakSpace, ' ')
    .split(/[<\n]/)
    .map((line) => line.slice(line.indexOf('>') + 1).trim())
    .filter((line) => line !== '');
}

const tableHeader = [
  ['Item name', 'Quantity', 'Unit of', 'quantity', 'Net', 'unit price /', 'Unit price /', 'Tax base'],
  ['VAT rate', 'VAT value', 'Net amount', 'of row', 'Amount /', 'Amount', 'with VAT'],
].flat();

it('prints every label and value in reading order', () => {
  const document = {
    ...minimal,
    settings: { kind: 'credit-note' },
    serviceNote: 'Example Billing | billing.example.com',
    documentNumber: 'TK-2027-71',
    referenceNumber: 'TK-2027-66',
    sellerName: 'Tandem Kite Works',
    sellerAddress: '27 Example Street',
    sellerTaxNumber: '00000027-0-00',
    sellerRegistrationNumber: '00002742',
    sellerCommunityVatNumber: 'EX00000027',
    bankAccount: 'EX00 0027',
    sellerStatus: 'Hobby maker',
    customerName: 'Casey Example',
    customerAddress: '35 Placeholder Lane',
    customerTaxNumber: '00000350-0-00',
    paymentMethod: 'cash',
    fulfilmentDate: '2027-05-06',
    issueDate: '2027-05-24',
    dueDate: '2027-05-07',
    periodStart: '2027-04-05',
    periodEnd: '2027-04-27',
    items: [
      { description: 'Stunt kite', quantity: '-2', unit: 'pcs', unitCost: '735', vatRate: '20' },
      { description: 'Windsock', note: 'Used', quantity: '-1', unitCost: '640', vatCode: 'MGN', vatCodeName: 'Margin' },
    ],
  };

  expect(fillLines(document)).toStrictEqual(
    [
      ['CANCELLATION INVOICE'],
      ['Cancelled invoice:', 'TK-2027-66', 'Number:', 'TK-2027-71'],
      ['Seller: Tandem Kite Works', '27 Example Street'],
      ['Local tax number:', '00000027-0-00'],
      ['Registration number:', '00002742', 'Community VAT no.:', 'EX00000027'],
      ['Bank account no.:', 'EX00 0027', 'Hobby maker'],
      ['Buyer: Casey Example', '35 Placeholder Lane', 'Local tax number:', '00000350-0-00'],
      ['Payment via:', 'cash', 'Delivered:', '2027.05.06.'],
      ['Issued on:', '2027.05.24.', 'Payment due on:', '2027.05.07.'],
      ['Currency:', 'HUF', 'Supplied in period:', '2027.04.05.-2027.04.27.', 'Settlement/payment by the period'],
      tableHeader,
      ['Stunt kite', '-2,00', 'pcs', '735,00', '20%', '-294,00', '-1 470,00', '-1 764,00'],
      ['Windsock', '-1,00', '640,00', 'MGN', '0,00', '-640,00', '-640,00'],
      ['Margin, Used Exemption details: Margin'],
      ['Invoice summary:', 'Net invoice value', '-2 110,00 HUF', 'VAT rate and VAT value'],
      ['20%', '-294,00 HUF', 'MGN', '0,00 HUF', 'Margin'],
      ['VAT charged in total', '-294,00 HUF'],
      ['Gross total of the invoice', '-2 404,00 HUF'],
      ['Amount payable:', '-2 404,00 HUF'],
      ['Made with: Example Billing | billing.example.com'],
    ].flat(),
  );
});

it('drops the labels of blank fields', () => {
  const blank = { documentNumber: ' ', bankAccount: '\n', customerTaxNumber: ' ', serviceNote: ' ', sellerStatus: ' ' };

  expect(fillLines({ ...minimal, ...blank })).toStrictEqual(
    [
      ['INVOICE', 'Seller:', 'Buyer:', 'Currency:', 'HUF'],
      tableHeader,
      ['Invoice summary:', 'Net invoice value', '0,00 HUF', 'VAT charged in total', '0,00 HUF'],
      ['Gross total of the invoice', '0,00 HUF', 'Amount payable:', '0,00 HUF'],
    ].flat(),
  );
});
