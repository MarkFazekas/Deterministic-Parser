import { expect, it } from 'vitest';

import { fillDocument } from '../index';

const minimal = { template: 'invoice/stripe/0001', currency: 'USD' };
const full = {
  ...minimal,
  invoiceNumber: '0417-22',
  issueDate: '2027-03-09',
  dueDate: '2027-03-24',
  customFields: [{ name: 'Project', value: 'Harbour lights' }],
  sellerName: 'Brightwater Widgets LLC',
  sellerHandle: '@brightwater',
  sellerAddress: '14 Example Street\nSample City',
  sellerPhone: '555-0100',
  sellerEmail: 'billing@brightwater.example.com',
  sellerTaxIds: [{ name: 'EX EIN', value: '00-0000014' }],
  clientName: 'Northfield Test Industries Inc.',
  clientAddress: '200 Sample Avenue',
  clientPhone: '555-0199',
  clientEmail: 'accounts@northfield.example.com',
  clientTaxIds: [{ name: 'TL VAT', value: 'TL000000200' }],
  shipTo: 'Northfield Warehouse',
  memo: 'Welcome back.',
  items: [
    { description: 'Light service\nMar 9–Apr 9, 2027', unitCost: '86.4', quantity: '3' },
    { description: 'Unused time', unitCost: '-7.25', quantity: '1' },
  ],
  footer: 'Payment is due within 15 days.',
  bankName: 'Example Bank',
};

function fill(document: unknown): string {
  const outcome = fillDocument(document);
  if (!outcome.ok) {
    throw new Error(JSON.stringify(outcome.problems));
  }
  return outcome.html;
}

/** The lines of text that a reader sees; the values in these tests need no unescaping. */
function printedLines(html: string): string[] {
  return html
    .slice(html.indexOf('<body>'))
    .split(/[<\n]/)
    .map((line) => line.slice(line.indexOf('>') + 1).trim())
    .filter((line) => line !== '');
}

it('prints every label and value in reading order', () => {
  expect(printedLines(fill({ ...full, reverseCharge: true }))).toStrictEqual([
    'Invoice',
    'Invoice number',
    '0417-22',
    'Date of issue',
    'March 9, 2027',
    'Date due',
    'March 24, 2027',
    'Project',
    'Harbour lights',
    // In the place of the logo.
    'Brightwater Widgets LLC',
    'Brightwater Widgets LLC',
    '@brightwater',
    '14 Example Street',
    'Sample City',
    '555-0100',
    'billing@brightwater.example.com',
    'EX EIN',
    '00-0000014',
    'Bill to',
    'Northfield Test Industries Inc.',
    '200 Sample Avenue',
    '555-0199',
    'accounts@northfield.example.com',
    'TL VAT',
    'TL000000200',
    'Ship to',
    'Northfield Warehouse',
    '$251.95 USD due March 24, 2027',
    'Pay online',
    'Welcome back.',
    'Description',
    'Qty',
    'Unit price',
    'Tax',
    'Amount',
    'Light service',
    'Mar 9–Apr 9, 2027',
    '3',
    '$86.40',
    '0%',
    '[1]',
    '$259.20',
    'Unused time',
    '1',
    '0%',
    '[1]',
    '-$7.25',
    'Subtotal',
    '$251.95',
    'Total',
    '$251.95',
    'Amount due',
    '$251.95 USD',
    'Payment is due within 15 days.',
    '[1] Tax to be paid on reverse charge basis',
    'Pay $251.95 with a bank transfer',
    'Bank transfers can take up to two business days. To pay via bank transfer, transfer funds using the following bank information.',
    'Bank name',
    'Example Bank',
    'Reference',
    '0417-22',
    '0417-22 · $251.95 USD due March 24, 2027',
  ]);
});

it('prints no label without its value, and not what is switched off', () => {
  const settings = { payOnline: false, footerReference: false };

  expect(printedLines(fill({ ...minimal, settings, invoiceNumber: ' ', shipTo: ' \n', footer: ' ' }))).toStrictEqual([
    'Invoice',
    'Bill to',
    '$0.00 USD due',
    'Description',
    'Qty',
    'Unit price',
    'Amount',
    'Subtotal',
    '$0.00',
    'Total',
    '$0.00',
    'Amount due',
    '$0.00 USD',
  ]);
});

it('prints a logo instead of the large name', () => {
  const logo =
    'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==';
  const html = fill({ ...minimal, sellerName: 'Brightwater Widgets LLC', logo });

  expect(html).toContain(`<img class="logo" src="${logo}" alt="Logo">`);
  expect(html).not.toContain('class="logo-name"');
});

it('draws the bar in the colour of the seller', () => {
  expect(fill({ ...minimal, accentColor: '#0b7a75' })).toContain('<rect width="1" height="1" fill="#0b7a75"');
});
