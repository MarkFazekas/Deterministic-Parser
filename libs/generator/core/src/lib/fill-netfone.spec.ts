import { expect, it } from 'vitest';

import { fillDocument } from '../index';

const minimal = { template: 'invoice/netfone/0001', currency: 'HUF' };

/** The one that does not break, which stands between the thousands. */
const space = '\u{A0}';

/** The lines of text that a reader sees. */
function fillLines(document: object): string[] {
  const outcome = fillDocument(document);
  const html = outcome.ok ? outcome.html : JSON.stringify(outcome.problems);
  return html
    .slice(html.indexOf('<body>'))
    .replaceAll(space, ' ')
    .split(/[<\n]/)
    .map((line) => line.slice(line.indexOf('>') + 1).trim())
    .filter((line) => line !== '');
}

const header = ['Description', 'VAT (%)', 'Quantity', 'Unit price', 'Net value (Ft)', 'Tax value', 'Gross value (Ft)'];

it('prints every label and value in reading order', () => {
  const document = {
    ...minimal,
    customerNumber: '700063',
    invoiceNumber: 'LFI-63',
    supplyDate: '2027-05-06',
    issueDate: '2027-05-24',
    dueDate: '2027-06-07',
    paymentMethod: 'Card',
    barcode: '0014',
    sellerName: 'Fin & Lamp',
    sellerAddress: '63 Example Street',
    sellerBank: 'Example Bank',
    sellerAccount: '0063',
    sellerTaxNumber: '00000063-0-00',
    sellerPhone: '+0063',
    sellerEmail: 'desk@example.com',
    sellerWebsite: 'www.example.com',
    customerName: 'Casey Example',
    customerAddress: '35 Placeholder Lane',
    customerTaxNumber: '00000350-0-00',
    mailingAddress: 'Casey, 35 Placeholder Lane',
    sections: [
      {
        contractNumber: 'LF-7',
        contractName: 'Night guide',
        phoneNumber: '0064',
        name: 'Interpreters',
        items: [{ description: 'Welsh', duration: '4:30', unit: 'min', unitCost: '150.5', vatRate: '20' }],
      },
    ],
    notice: 'Closed on Friday.',
    legalNotes: 'Fictional.',
  };

  expect(fillLines(document)).toStrictEqual(
    [
      ['Customer number: 700063', 'INVOICE'],
      ['Fin &amp; Lamp', '63 Example Street', 'Bank: Example Bank', '0063', 'Tax number: 00000063-0-00'],
      ['Contact:', 'Phone: +0063', 'E-mail: desk@example.com', 'Web: www.example.com'],
      ['Buyer:', 'Casey Example', '35 Placeholder Lane', 'Tax number: 00000350-0-00', 'Casey, 35 Placeholder Lane'],
      ['Customer no.', '700063', 'Date of supply', '2027.05.06', 'Invoice date', '2027.05.24'],
      ['Payment due', '2027.06.07', 'Payment method', 'Card', 'Invoice no.', 'LFI-63'],
      header,
      ['Contract LF-7 Night guide', 'Phone number: 0064', 'Interpreters'],
      ['Welsh', '20', '4:30 min', '150,5', '677,25', '135,45', '812,7'],
      ['0064 total', '677,25', '135,45', '812,7', 'Contract LF-7 total', '677,25', '135,45', '812,7'],
      ['Rounding difference', '0', '1 pc', '0,3', '0,3', '0', '0,3'],
      ['Total', '678', '135', '813', 'Invoice value before tax', '678', 'Tax summary:'],
      ['0% tax base', '0Ft', 'Tax value', '0', '20% tax base', '677Ft', 'Tax value', '135'],
      ['Total invoice value:', '813', 'that is -eight hundred thirteen Ft-', 'To be paid:', '813'],
      ['*Contains intermediated services', 'Closed on Friday.', 'Fictional.'],
    ].flat(),
  );
});

it('drops the labels of blank fields, but not those of the cells', () => {
  const blank = {
    customerNumber: ' ',
    sellerBank: ' ',
    sellerTaxNumber: '\n',
    sellerPhone: ' ',
    sellerEmail: ' ',
    sellerWebsite: ' ',
    customerTaxNumber: ' ',
    mailingAddress: ' ',
    notice: ' ',
    legalNotes: ' ',
    settings: { resoldServices: false },
  };

  expect(fillLines({ ...minimal, ...blank })).toStrictEqual(
    [
      ['INVOICE', 'Buyer:'],
      ['Customer no.', 'Date of supply', 'Invoice date', 'Payment due', 'Payment method', 'Invoice no.'],
      header,
      ['Total', '0', '0', '0', 'Invoice value before tax', '0', 'Tax summary:'],
      ['Total invoice value:', '0', 'that is -zero Ft-', 'To be paid:', '0'],
    ].flat(),
  );
});
