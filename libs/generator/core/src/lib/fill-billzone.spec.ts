import { expect, it } from 'vitest';

import { fillDocument } from '../index';

const minimal = { template: 'invoice/billzone/0001', currency: 'HUF' };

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
  ['Description', 'Item name', 'Quantity', 'How many', 'UOM', 'Quantity unit'],
  ['Unit price', 'Net unit price', '(HUF)', 'Amount', 'Net value', '(HUF)', 'VAT', 'Tax'],
  ['VAT amount', 'Tax value', '(HUF)', 'Gross amount', 'Gross value', '(HUF)'],
].flat();
const summaryHeader = [
  ['VAT rate', 'Tax rate', 'VAT basis', 'Tax basis', '(HUF)'],
  ['VAT amount', 'Tax value', '(HUF)', 'Gross amount', 'Invoice value', '(HUF)'],
].flat();

it('prints every label and value in reading order', () => {
  const document = {
    ...minimal,
    sellerName: 'Saddle & Spoke',
    sellerAddress: '63 Example Street',
    sellerWebsite: 'spoke.example.com',
    sellerTaxNumber: '00000063-0-00',
    sellerEuVatNumber: 'EX00000063',
    paymentMethod: 'CARD',
    bankName: 'Example Bank',
    bankAccount: '0063',
    iban: 'EX00 0063',
    swiftCode: 'EXAMPLE0',
    customerName: 'Casey Example',
    customerAddress: '35 Placeholder Lane',
    customerTaxNumber: '00000350-0-00',
    customerEuVatNumber: 'EX00000350',
    partnerCode: 'P-0417',
    invoiceNumber: 'SP-2027-063',
    issueDate: '2027-05-24',
    fulfilmentDate: '2027-05-06',
    dueDate: '2027-06-07',
    items: [
      { description: 'Horn', quantity: '2', unit: 'pcs', unitCost: '735.5', vatRate: '20', vatCode: 'K1' },
      { description: 'Route map', unitCost: '640' },
    ],
    comment: 'Ring twice.',
    serviceName: 'billing.example.com',
    serviceVersion: '7.0.3',
  };

  expect(fillLines(document)).toStrictEqual(
    [
      ['Invoice', '/ e-Invoice', 'Issuer', '/ Seller', 'Saddle &amp; Spoke', '63 Example Street', 'spoke.example.com'],
      ['00000063-0-00', 'EX00000063', 'Payment Information', '/ Details of payment'],
      ['CARD - Example Bank', '0063', 'EX00 0063', 'EXAMPLE0'],
      ['Customer', '/ Buyer', 'Casey Example', '35 Placeholder Lane'],
      ['VAT registration No. / Group identification No.', '/ Tax number / Group number', '00000350-0-00'],
      ['EU VAT number', '/ Community tax ID', 'EX00000350', 'Partner code', '/ Buyer code', 'P-0417'],
      ['Invoice No.', '/ Document no.', 'SP-2027-063', 'Invoice date', '/ Issued on', '2027. May 24.'],
      ['Delivery date', '/ Date of fulfilment', '2027. May 06.'],
      ['Payment due', '/ Payment deadline', '2027. Jun 07.'],
      itemHeader,
      ['Horn', '2', 'pcs', '735.50', '1,471.00', '20% (K1)', '294.20', '1,765.20'],
      ['Route map', '1', '640.00', '640.00', '0%', '0.00', '640.00'],
      ['Ring twice.'],
      summaryHeader,
      ['20% (K1)', '1,471', '294', '1,765', '0%', '640', '0', '640'],
      ['Sum', '/ Altogether', '2,111', '294', '2,405'],
      ['Invoice total', '/ Final amount payable', '2,405 HUF'],
      ['Service provider', '/ Contractor', 'billing.example.com', 'Issuer', '/ Seller', '7.0.3'],
      ['Saddle &amp; Spoke', '63 Example Street', 'spoke.example.com;'],
      ['Example Bank; 0063; IBAN: EX00 0063; SWIFT: EXAMPLE0;'],
    ].flat(),
  );
});

it('drops the labels of blank fields', () => {
  const blank = { sellerName: ' ', iban: '\n', partnerCode: ' ', invoiceNumber: ' ', comment: ' ', serviceName: ' ' };

  expect(fillLines({ ...minimal, ...blank })).toStrictEqual(
    [
      ['Invoice', '/ e-Invoice', 'Issuer', '/ Seller', 'Customer', '/ Buyer'],
      itemHeader,
      summaryHeader,
      ['Sum', '/ Altogether', '0', '0', '0', 'Invoice total', '/ Final amount payable', '0 HUF'],
      ['Issuer', '/ Seller'],
    ].flat(),
  );
});
