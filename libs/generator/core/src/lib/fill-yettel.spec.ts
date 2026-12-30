import { expect, it } from 'vitest';

import { fillDocument } from '../index';

const minimal = { template: 'invoice/yettel/0001', currency: 'HUF' };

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

it('prints every label and value in reading order', () => {
  const document = {
    ...minimal,
    invoiceNumber: 'WW-63',
    periodStart: '2027-05-01',
    periodEnd: '2027-05-31',
    issueDate: '2027-06-04',
    dueDate: '2027-07-01',
    supplyDate: '2027-06-30',
    paymentMethod: 'Card',
    customerNumber: '700063',
    billingId: '9063',
    brandName: 'Walrus',
    qrCode: 'https://pay.example.com/WW-63',
    sellerName: 'Walrus & Whispers',
    sellerAddress: '63 Example Street',
    sellerTaxNumber: '00000063-0-00',
    sellerAccount: '0063',
    sellerWebsite: 'www.example.com',
    sellerPhone: '+0063',
    customerName: 'Casey Example',
    customerAddress: '35 Placeholder Lane',
    customerTaxNumber: '00000350-0-00',
    payerName: 'Jules Example',
    payerAddress: '36 Placeholder Lane',
    directDebitId: '0900',
    notes: 'Fictional.',
    signatureNote: 'Not signed.',
    software: 'Example Ledger',
    certificateText: 'Tested',
    appendixNote: 'A walrus whispers twice.',
    sections: [
      {
        phoneNumber: '0064',
        name: 'Tales',
        items: [
          {
            classification: '00.1',
            description: 'Owl',
            periodStart: '2027-05-01',
            periodEnd: '2027-05-15',
            calls: '7',
            quantity: '15/30',
            unit: 'day',
            unitCost: '4100.4',
            vatRate: '20',
          },
        ],
      },
    ],
    serviceNote: 'Closed on Friday.',
    previousInvoiceNumber: 'WW-7',
    previousInvoiceDate: '2027-05-05',
    previousBalance: '900',
    payments: [{ date: '2027-05-24', amount: '850' }],
  };
  const seller = [
    ['Walrus &amp; Whispers', '63 Example Street', 'Tax administration number: 00000063-0-00', 'Bank account: 0063'],
    ['www.example.com - Customer service: +0063'],
  ].flat();
  const customer = ['Buyer name, address', '/Customer name, address', 'Casey Example', '35 Placeholder Lane'];
  const dates = [
    ['Invoiced period', '/Billing period', '2027.05.01. - 2027.05.31.', 'Date of bill', '/Invoice date', '2027.06.04.'],
  ].flat();
  const amounts = ['2050,20', '410,04', '2460,24'];

  expect(fillLines(document)).toStrictEqual(
    [
      ['Bill / Invoice', 'Original invoice, copy 1 (1/1)'],
      customer,
      seller,
      ['Invoice payer', '/Bill payer', 'Jules Example', '36 Placeholder Lane'],
      dates,
      ['Pay no later than', '/Payment due date', '2027.07.01.', 'Day of supply', '/Fulfillment date', '2027.06.30.'],
      ['Way to pay', '/Method of payment', 'Card', 'Bill number', '/Invoice number', 'WW-63'],
      ['Walrus number', '/Walrus ID', '700063', 'Invoicing number', '/Billing ID', '9063'],
      ['To pay', '2 460,00 Ft'],
      ['Fees of the period', 'Net amount Ft', 'VAT amount Ft', 'Total Ft', 'Fees of services at SIM level'],
      ['Fees of telecom services', '2 050,20', '410,04', '2 460,24', 'Total', '2 050,20', '410,04', '2 460,24'],
      ['Items that change the amount to pay', 'No item changes the amount to pay'],
      ['To pay', '2 050,00', '410,00', '2 460,00'],
      ['Your tax number: 00000350-0-00', 'Your ID for', 'direct debit', ': 0900 Fictional.'],
      ['Scan this QR code to pay by bank card online!', 'Not signed.', 'Example Ledger', 'Tested'],
      ['Example Ledger', 'Bill annex / Invoice Appendix'],
      dates,
      ['Bill number', '/Invoice number', 'WW-63'],
      seller,
      customer,
      ['A walrus whispers twice.', 'Fees of the period', 'Fees of services at SIM level', 'Mobile number 0064'],
      ['Telecom services', 'Description', 'Period', 'Number', 'of calls', 'pcs', 'Invoiced', 'quantity'],
      ['Invoiced', 'unit', 'Net', 'unit price', 'Ft', 'VAT', 'rate %'],
      ['Net', 'amount Ft', 'VAT', 'amount Ft', 'Total Ft'],
      ['Tales', 'CPA 00.1', 'Owl', '05.01. - 05.15.', '7', '15/30', 'day', '4100,40', '20', ...amounts],
      ['Total', ...amounts],
      ['All fees at SIM level', 'Description', 'Net', 'amount Ft', 'VAT', 'amount Ft', 'Total Ft'],
      ['Telecom services', ...amounts, '0064 mobile number fees', ...amounts],
      ['Bill summary', 'Summary by SIM and by bill', 'Mobile number', 'Telecom', 'services Ft'],
      ['Non-telecom', 'services Ft', 'Net', 'amount Ft', 'VAT', 'amount Ft', 'Total Ft'],
      ['Items that change', 'the payment Ft', 'To pay Ft'],
      ['0064', '2050,20', '0,00', ...amounts, '0,00', '2460,24'],
      ['Fees in total', '2050,20', '0,00', ...amounts, '0,00', '2460,24'],
      ['Closed on Friday.', 'Settlement information', 'Description', 'Date', 'Total Ft'],
      ['Balance at the last invoice (invoice number: WW-7 )', '2027.05.05.', '900,00'],
      ['Financial settlements', 'Payment', '2027.05.24.', '-850,00', 'Remaining balance', '50,00'],
      ['Balance of this invoice', '2460,00', 'Closing balance', '2510,00'],
      ['Payments received and processed until 2027.06.04. are listed here.'],
      ['VAT summary', 'VAT rates of telecom services', 'Tax rate', 'VAT base Ft', 'VAT amount Ft'],
      ['20% VAT rate', 'CPA 00.1', '2050,20', '410,04', 'Total', '2050,20', '410,04'],
    ].flat(),
  );
});

it('drops the texts of blank fields, but not the labels in front of values', () => {
  const lines = fillLines({ ...minimal, sellerPhone: ' ', customerTaxNumber: ' ', notes: ' ', software: ' ' });

  expect(lines).toContain('Customer number');
  expect(lines).toContain('There are no fees to invoice.');
  expect(lines.join('\n')).not.toMatch(/Customer service|Your|Scan|summary|Balance at|received|Mobile/);
});
