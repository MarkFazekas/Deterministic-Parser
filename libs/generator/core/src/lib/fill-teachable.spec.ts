import { expect, it } from 'vitest';

import { fillDocument } from '../index';

const minimal = { template: 'invoice/teachable/0001', currency: 'USD' };
const full = {
  ...minimal,
  schoolName: 'Brightwater Art School',
  ownerName: 'Brightwater Widgets LLC',
  supplierAddress: '14 Example Street\nSample City',
  supplierTaxId: 'EX000000014',
  customerName: 'Casey Example',
  customerEmail: 'casey@example.com',
  billingAddress: 'Northfield Test Industries Inc.\n200 Sample Avenue',
  customerTaxId: 'XX000000200',
  deliveryAddress: 'Northfield Warehouse',
  orderNumber: '20417',
  purchaseDate: '2027-03-09',
  issueDate: '2027-03-11',
  paymentMethod: 'Visa- *0000',
  cardholder: 'C. Example',
  productName: 'Watercolour Basics',
  productId: '20001',
  price: '64',
  discountCode: 'WELCOME',
  discount: '12.80',
  reverseCharge: true,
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
  expect(printedLines(fill(full))).toStrictEqual([
    'Brightwater Art School',
    'Thanks for purchasing Watercolour Basics',
    'Contact Information',
    'Casey Example',
    'casey@example.com',
    'Billing Info',
    'Northfield Test Industries Inc.',
    '200 Sample Avenue',
    'Tax ID: XX000000200',
    'Delivery Address',
    'Northfield Warehouse',
    'Order Number: 20417',
    'Purchased Date: 09 Mar 2027',
    'Issued Date: 11 Mar 2027',
    'Payment Method',
    'Visa- *0000',
    'C. Example',
    'Watercolour Basics (ID: 20001)',
    '$64',
    'Discount (WELCOME)',
    '-$12.80',
    'Subtotal',
    '$51.20',
    'Tax',
    '$0',
    'Total (USD)',
    '$51.20',
    'This invoice is subject to the reverse charge rule in the country of receipt.',
    'Provider',
    'Brightwater Art School',
    'Brightwater Widgets LLC',
    'Supplier',
    'Teachable',
    '14 Example Street',
    'Sample City',
    'Tax ID: EX000000014',
    'Questions about this payment? Contact',
    'Brightwater Art School',
    '© Brightwater Widgets LLC',
  ]);
});

it('prints no label without its value', () => {
  const blank = { schoolName: ' ', customerName: ' \n', orderNumber: ' ', deliveryAddress: ' ', productName: ' ' };

  expect(printedLines(fill({ ...minimal, ...blank }))).toStrictEqual([
    '$0',
    'Subtotal',
    '$0',
    'Tax',
    '$0',
    'Total (USD)',
    '$0',
    'Supplier',
    'Teachable',
  ]);
});

it('prints a logo instead of the name above the title', () => {
  const logo =
    'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==';
  const html = fill({ ...full, logo });

  expect(html).toContain(`<img class="logo" src="${logo}" alt="Logo">`);
  expect(html).not.toContain('class="school"');
});
