import { expect, it } from 'vitest';

import { fillDocument } from '../index';

const minimal = { template: 'invoice/postal-services/0001', currency: 'HUF' };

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

it('prints every label and value in reading order', () => {
  const document = {
    ...minimal,
    invoiceNumber: 'MR-63',
    sellerName: 'Moon & Rental',
    sellerAddress: '63 Example Street',
    sellerAccount: '0063',
    sellerSwift: 'EXAMPLE0',
    sellerIban: 'XX00 0063',
    sellerTaxNumber: '00000063-0-00',
    sellerGroupTaxNumber: '00000064-0-00',
    sellerEuTaxNumber: 'XX00000064',
    issueDate: '2027-06-04',
    supplyDate: '2027-06-30',
    dueDate: '2027-07-01',
    paymentMethod: 'Card',
    orderNumber: '6301',
    agreementNumber: '8801',
    identifier: 'MRT',
    contractNumber: '9901',
    mailingAddress: 'Letter box 35',
    siteAddress: 'Workshop',
    buyerName: 'Casey Example',
    buyerAddress: '35 Placeholder Lane',
    buyerCode: '3501',
    buyerTaxNumber: '00000350-0-00',
    items: [
      { articleNumber: '71', description: 'Moon', unit: 'PC', quantity: '3', unitPrice: '1500', vatRate: '20' },
      { articleNumber: '72', description: 'Stars', unit: 'KG', unitPrice: '5000', pricePer: '10', vatRate: '20' },
    ],
    offices: [
      {
        name: 'Hill',
        periodStart: '2027-05-01',
        periodEnd: '2027-05-31',
        grossAmount: '5401',
        reducedGrossAmount: '5400',
        days: [
          { date: '2027-05-04', amount: '3000' },
          { date: '2027-05-05', amount: '1500' },
        ],
      },
      { name: 'Pier', grossAmount: '600', days: [{ date: '2027-05-06', amount: '500' }] },
    ],
    paymentNote: 'Thanks.',
    referenceNote: 'Say MR-63 twice.',
    footer: 'Fictional.',
  };

  expect(fillLines(document)).toStrictEqual(
    [
      ['INVOICE', 'Invoice number:', 'MR-63', 'Issuer of the invoice:', 'Moon &amp; Rental', '63 Example Street'],
      ['Bank account number:', '0063', 'SWIFT:', 'EXAMPLE0', 'IBAN:', 'XX00 0063'],
      ['Tax authority number:', '00000063-0-00', 'Group identification no.:', '00000064-0-00'],
      ['EU tax identification no.:', 'XX00000064'],
      ['Date of invoice:', '2027.06.04', 'Date of supply:', '2027.06.30', 'Payment deadline:', '2027.07.01'],
      ['Payment method:', 'Card', 'Currency:', 'HUF', 'Order number:', '6301', 'Agreement identifier:', '8801'],
      ['Identifier:', 'MRT', 'Customer contract no.:', '9901'],
      ['Mailing address:', 'Letter box 35', 'Name and address of site:', 'Workshop'],
      ['Buyer name, registered seat:', 'Casey Example', '35 Placeholder Lane'],
      ['Buyer code:', '3501', 'Buyer tax authority number:', '00000350-0-00'],
      ['Tariff no.', 'Article no.', 'Description', 'VAT%'],
      ['Un.', 'Quantity', 'Unit price', 'Net price', 'Discount', 'Surcharge', 'VAT base', 'VAT content', 'Gross'],
      ['_'.repeat(91)],
      ['71', 'Moon', '20%', 'PC', '3', '1.500', '4.500', '0', '0', '4.500', '900', '5.400'],
      ['72', 'Stars', '20%', 'KG', '1', '5.000', '500', '0', '0', '500', '100', '600', 'HUF/10 KG'],
      ['VAT%', 'BASE', 'DISCOUNT', 'SURCHARGE', 'TAXABLE', 'VAT DUE', 'TOTAL'],
      ['20%', '5.000', '0', '0', '5.000', '1.000', '6.000'],
      ['TOTAL', '5.000', '0', '0', '5.000', '1.000', '6.000'],
      ['INVOICE GRAND TOTAL', '6.000'],
      ['Informational data', 'Agreement', 'identifier', 'Post office', 'Inv. period', 'start', 'Inv. period', 'end'],
      ['Net', 'Gross', 'Less disc.', 'net', 'Less disc.', 'gross'],
      ['8801', 'Hill', '2027.05.01', '2027.05.31', '4.500', '5.401', '4.500', '5.400'],
      ['8801', 'Pier', '500', '600', '500', '600'],
      ['Informational data in detail (net value without the discount and the fuel surcharge)'],
      ['Agreement', 'identifier', 'Post office', "Buyer's own", 'identifier', "Buyer's own name for it"],
      ['Posting day', 'date', "Day's value"],
      ['8801', 'Pier', '2027.05.06', '500', '8801', 'Hill', '2027.05.04', '3.000', '2027.05.05', '1.500'],
      ['Total', '5.000', 'Thanks.', 'Say', 'MR-63', 'twice.', 'Moon &amp; Rental', 'Fictional.'],
    ].flat(),
  );
});

it('drops the labels of blank fields and the last page', () => {
  const lines = fillLines({ ...minimal, invoiceNumber: ' ', sellerIban: ' ', buyerCode: ' ', paymentNote: ' ' });

  expect(lines.slice(0, 4)).toStrictEqual(['INVOICE', 'Issuer of the invoice:', 'Currency:', 'HUF']);
  expect(lines.at(-2)).toBe('INVOICE GRAND TOTAL');
});
