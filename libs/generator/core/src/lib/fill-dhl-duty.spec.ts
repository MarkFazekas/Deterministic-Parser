import { expect, it } from 'vitest';

import { fillDocument } from '../index';

const minimal = { template: 'invoice/dhl-duty/0001', currency: 'HUF' };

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

const itemHeader = ['Name of charge', 'Unit', 'Net amount', 'Net total', 'VAT %', 'VAT', 'Gross amount'];
const breakdownHeader = ['Code', 'Name of code', 'VAT%', 'Total tax base', 'VAT'];

it('prints every label and value in reading order', () => {
  const document = {
    ...minimal,
    invoiceNumber: 'LMP-63',
    waybillNumber: '0063',
    partnerCode: 'WALK-IN',
    issueDate: '2027-05-24',
    dueDate: '2027-06-07',
    supplyDate: '2027-05-06',
    sellerName: 'Moth & Lantern',
    sellerTaxNumber: '00000063-0-00',
    sellerAddress: '63 Example Street',
    sellerWebsite: 'www.example.com',
    consigneeName: 'Casey Example',
    consigneeAddress: '35 Placeholder Lane',
    consigneeTaxNumber: 'XX00000350',
    senderIataCode: 'XAA',
    consigneeIataCode: 'XBB',
    customsNumber: 'DECL-63',
    items: [{ description: 'Storage', quantity: '2', unitCost: '735.5', vatRate: '20', vatCode: 'S1' }],
    customsDuty: '630',
    importVat: '2100',
    chargesVatCode: 'P9',
    chargesVatCodeName: 'Customs',
    remarks: 'Bring this page.',
    paymentTerms: 'Card',
    issueNote: 'Printed at the counter.',
  };

  expect(fillLines(document)).toStrictEqual(
    [
      ['Moth &amp; Lantern', '00000063-0-00', '63 Example Street', 'www.example.com', '*  0 0 6 3  *', 'Invoice'],
      ['Consignee contact :', 'Casey Example', '35 Placeholder Lane', 'Tax number: XX00000350'],
      ['Partner code', ':', 'WALK-IN', 'Invoice number', ':', 'LMP-63', 'Waybill number', ':', '0063'],
      ['Date', ':', '24/05/2027', 'Due date', ':', '07/06/2027'],
      ['Shipment details', 'Sender IATA code:', 'XAA', 'Consignee IATA code:', 'XBB'],
      ['Consignee:', 'Casey Example', '35 Placeholder Lane'],
      ['Contents:', 'Identification number:', 'DECL-63', 'Date of supply:', '06/05/2027'],
      ['Billing details LMP-63', ...itemHeader],
      ['Storage', '2', '735.50', '1,471.00', '20.00', '294.20', '1,765.20'],
      ['Total:', '1,471.00', '294.20', '1,765.20'],
      ['VAT breakdown', ...breakdownHeader, 'S1', '20.00', '1,471.00', '294.20'],
      ['P9', 'Customs', '0.00', '2,730.00', '0.00', 'Total VAT', '294.20'],
      ['Public charges notice', 'Public charge details', 'Amount'],
      ['Duty charges for identification number DECL-63', '630.00'],
      ['VAT charges for identification number DECL-63', '2,100.00', '0063', '0.00'],
      ['Total public charges', '2,730.00', 'Other charges payable by this invoice', '1,765.20'],
      ['Total payable', '4,495.20', 'Remarks', 'Bring this page.', 'Payment terms:', 'Card'],
      ['*  4 , 4 9 5 . 2 0  *', '*  L M P - 6 3  *', 'Printed at the counter.'],
      ['Amount payable: HUF', '4,495.20'],
    ].flat(),
  );
});

it('drops the lines of blank fields and the barcodes of missing numbers', () => {
  const blank = { sellerName: ' ', sellerWebsite: '\n', consigneeTaxNumber: ' ', remarks: ' ', waybillNumber: ' ' };
  const lines = fillLines({ ...minimal, ...blank });

  expect(lines.slice(0, 3)).toStrictEqual(['Invoice', 'Consignee contact :', 'Partner code']);
  expect(lines.filter((line) => line.startsWith('*'))).toStrictEqual(['*  0 . 0 0  *']);
  expect(lines).not.toContain('Tax number:');
});
