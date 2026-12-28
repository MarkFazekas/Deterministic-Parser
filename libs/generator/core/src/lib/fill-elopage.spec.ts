import { HtmlValidate } from 'html-validate/node';
import { describe, expect, it } from 'vitest';

import { fillDocument } from '../index';

const minimal = { template: 'invoice/elopage/0001', currency: 'EUR' };
const logo =
  'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==';
const full = {
  ...minimal,
  kind: 'cancellation',
  sellerName: 'Brightwater Courses Ltd',
  sellerAddress: '14 Example Street\nSample City',
  sellerEmail: 'billing@brightwater.example.com',
  sellerTaxNumber: '0000000000',
  sellerVatIds: 'XX000000000\n\nYY000000000',
  resellerOf: 'brightwater-shop',
  customerName: 'Northfield Test Industries Inc.',
  customerContact: 'Alex Sample',
  customerEmail: 'alex@northfield.example.com',
  customerAddress: '200 Sample Avenue',
  customerVatId: 'ZZ00000000',
  customerId: '1000001',
  invoiceNumber: 'INV-2',
  issueDate: '2027-01-08',
  cancelledInvoiceNumber: 'INV-1',
  cancelledInvoiceDate: '2026-12-27',
  items: [
    {
      description: 'Woodworking',
      unitCost: '240.5',
      quantity: '1',
      productType: 'Online course',
      performanceDate: '2026-12-27',
      discount: '40.1',
      discountCode: 'SPRING10',
    },
  ],
  reverseChargeCountry: 'Testland',
  reverseChargeRate: '20',
  paymentDate: '2027-01-09',
  paymentTransactionId: '1000000002',
  paymentMethod: 'Credit card',
  cardLastDigits: '0002',
  paymentRecipient: 'Brightwater Courses Ltd',
  paymentIban: 'XX00 0000',
  paymentBic: 'XXXXXXXX',
  paymentUpdatedDate: '2027-01-09',
  paymentUpdatedTime: '09:05',
};

function fill(document: unknown): string {
  const outcome = fillDocument(document);
  if (!outcome.ok) {
    throw new Error(JSON.stringify(outcome.problems));
  }
  return outcome.html;
}

/** The pieces of text that a reader sees; the values in these tests need no unescaping. */
function printedTexts(html: string): string[] {
  return html
    .slice(html.indexOf('<body>'))
    .split(/[<\n]/)
    .map((text) => text.slice(text.indexOf('>') + 1).trim())
    .filter((text) => text !== '');
}

describe('a filled elopage invoice', () => {
  it('prints every label and value in reading order', () => {
    expect(printedTexts(fill(full))).toStrictEqual([
      'Payment provider and licensed reseller of',
      'brightwater-shop',
      'Brightwater Courses Ltd',
      '14 Example Street',
      'Sample City',
      'billing@brightwater.example.com',
      'Tax number:',
      '0000000000',
      'VAT ID XX000000000',
      'VAT ID YY000000000',
      'Northfield Test Industries Inc.',
      'Alex Sample',
      'alex@northfield.example.com',
      '200 Sample Avenue',
      'VAT ID:',
      'ZZ00000000',
      'Cancellation invoice',
      'Invoice No:',
      'INV-2',
      'Cancellation invoice for invoice no. INV-1 dated 27. December 2026',
      'Customer ID:',
      '1000001',
      'Customer email:',
      'alex@northfield.example.com',
      'Invoice Date:',
      '8. January 2027',
      'Pos',
      'Description',
      'Qty',
      'Net unit price',
      'Vat %',
      'Gross unit price',
      'Total gross',
      '1',
      'Woodworking',
      '1',
      '-240,50 €',
      '0,00 % *',
      '-240,50 €',
      '-240,50 €',
      'Online course, performance period: 27. December 2026',
      'Discount (SPRING10)',
      '1',
      '40,10 €',
      '0,00 % *',
      '40,10 €',
      '40,10 €',
      'Total',
      '-200,40 €',
      'Vat %',
      'Subtotal Net',
      'VAT',
      '0,00 %',
      '-200,40 €',
      '0,00 €',
      'Vat total',
      '-200,40 €',
      '0,00 €',
      '* Recipient of the service is liable for VAT according to reverse charge mechanism.',
      '** Recipient of the service is liable for VAT according to reverse charge mechanism. Valid VAT ID was applied, due to reverse charge mechanism the VAT was set to 0,00, and the VAT amount of Testland (20.0%) of -40,08 € has been deducted.',
      'Payment details',
      'time updated',
      'January 09, 2027 09:05',
      'Received payment:',
      '9. January 2027',
      'Transaction ID:',
      '1000000002',
      'Payment method:',
      'Credit card (**** **** **** 0002)',
      'Bank Details:',
      'Recipient:',
      'Brightwater Courses Ltd',
      'IBAN',
      'XX00 0000',
      'BIC',
      'XXXXXXXX',
      'Customer id:',
      '1000001',
      'Customer email:',
      'alex@northfield.example.com',
      'Invoice NO:',
      'INV-2',
      'Invoice Date:',
      '8. January 2027',
      'Total:',
      '-200,40 EUR',
      'Payment status:',
      'Paid',
      'We ask you to pay this invoice at the latest by the date of payment deadline above.',
      'You have several options to pay.',
      'Click here to pay',
      'or click the link in the email to get redirected to the payment page.',
    ]);
  });

  it('prints only the labels that are always there without any value', () => {
    expect(printedTexts(fill({ ...minimal, settings: { footer: false } }))).toStrictEqual([
      'Invoice',
      'Invoice No:',
      'Invoice Date:',
      'Pos',
      'Description',
      'Qty',
      'Net unit price',
      'Vat %',
      'Gross unit price',
      'Total gross',
      'Total',
      '0,00 €',
      'Vat %',
      'Subtotal Net',
      'VAT',
      '0,00 %',
      '0,00 €',
      '0,00 €',
      'Vat total',
      '0,00 €',
      '0,00 €',
    ]);
  });

  it('has a colon after the label of a VAT ID only if the seller is no reseller', () => {
    expect(printedTexts(fill({ ...minimal, sellerVatIds: 'XX0' }))).toContain('VAT ID:');
    expect(printedTexts(fill({ ...minimal, sellerVatIds: 'XX0', resellerOf: 'shop' }))).toContain('VAT ID XX0');
  });

  it('prints the payment method in bold unless a card is named', () => {
    expect(fill({ ...minimal, paymentMethod: 'PayPal' })).toContain('<dd><strong>PayPal</strong></dd>');
    expect(fill({ ...minimal, paymentMethod: 'Card', cardLastDigits: '0002' })).toContain(
      '<dd>Card (**** **** **** 0002)</dd>',
    );
  });

  it('calls a payment paid only with its date', () => {
    expect(printedTexts(fill({ ...minimal, paymentDate: '2027-01-09' }))).toContain('Paid');
    expect(printedTexts(fill({ ...minimal, paymentMethod: 'PayPal' }))).not.toContain('Paid');
  });

  it('has only the images that it gets', () => {
    expect(fill(minimal)).not.toContain('<img');
    expect(fill({ ...minimal, logo })).toContain(`<img class="logo" src="${logo}" alt="Logo">`);
    expect(fill({ ...minimal, resellerLogo: logo })).toContain('class="reseller-logo"');
  });

  it('names its language', () => {
    expect(fill({ ...minimal, settings: { language: 'de' } })).toContain('<main lang="de" class="de with-footer">');
  });
});

it.each([
  { name: 'minimal', document: minimal },
  { name: 'full', document: { ...full, logo, resellerLogo: logo } },
])('the HTML of the $name invoice is valid', async ({ document }) => {
  const report = await new HtmlValidate({ extends: ['html-validate:standard'] }).validateString(fill(document));

  expect(report.results.flatMap(({ messages }) => messages)).toStrictEqual([]);
});
