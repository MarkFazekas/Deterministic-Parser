import { describe, expect, it } from 'vitest';

import { fillDocument } from '../index';

const minimal = { template: 'invoice/shift-network/0001', currency: 'USD' };

/** The lines of text that a reader sees; the values in these tests need no unescaping. */
function fillLines(document: object): string[] {
  const outcome = fillDocument(document);
  const html = outcome.ok ? outcome.html : JSON.stringify(outcome.problems);
  return html
    .slice(html.indexOf('<body>'))
    .split(/[<\n]/)
    .map((line) => line.slice(line.indexOf('>') + 1).trim())
    .filter((line) => line !== '');
}

const top = ['Invoice', 'Date', 'Invoice #', 'Due Date'];
const tableHeader = ['Qty', 'Description', 'Unit Price', 'Total'];

describe('a filled Shift Network document', () => {
  it('prints every label and value in reading order', () => {
    const document = {
      ...minimal,
      sellerName: 'Brightwater Courses Ltd',
      sellerAddress: '14 Example Street\nSample City',
      clientName: 'Alex Sample',
      clientAddress: 'Northfield Test Industries Inc.\n200 Sample Avenue',
      invoiceNumber: '88104',
      issueDate: '2027-03-09',
      dueDate: '2027-04-10',
      items: [{ productNumber: 'PAINT01', description: 'Five modules.', unitCost: '50', quantity: '2' }],
      payments: [{ date: '2027-03-09', method: 'Cash', amount: '30' }],
      accessUrl: 'https://example.com/access',
      offersUrl: 'https://example.com/courses',
      supportEmail: 'help@example.com',
      supportPhone: '+1-555-0100',
    };

    expect(fillLines(document)).toStrictEqual([
      ...top,
      'March 9, 2027',
      '88104',
      '04/10/2027',
      'Brightwater Courses Ltd',
      '14 Example Street',
      'Sample City',
      'TO:',
      'Alex Sample',
      'Northfield Test Industries Inc.',
      '200 Sample Avenue',
      ...tableHeader,
      '2',
      'PAINT01 - $50.00 - Five modules.',
      '$50.00',
      '$100.00',
      'Total Purchases',
      '$100.00',
      'Payments Made',
      '3/9/2027',
      'Cash',
      '$30.00',
      'Total Payments &amp; Adjustments',
      '$30.00',
      'Payments Due',
      '4/10/2027',
      'Current',
      '$70.00',
      'Outstanding Balance',
      '$70.00',
      'Balance Due Now',
      '$70.00',
      'Access to Your Purchase:',
      'https://example.com/access',
      'Explore additional online programs and featured offerings here:',
      'https://example.com/courses',
      'Customer Support Email:',
      'help@example.com',
      'Customer Support Phone: +1-555-0100',
    ]);
  });

  it('drops the lines of blank contacts, but keeps the totals', () => {
    expect(fillLines({ ...minimal, accessUrl: ' ', supportPhone: '\n', sellerName: ' ' })).toStrictEqual([
      ...top,
      'TO:',
      ...tableHeader,
      'Total Purchases',
      '$0.00',
      'Payments Made',
      'Total Payments &amp; Adjustments',
      '$0.00',
      'Payments Due',
      'Current',
      '$0.00',
      'Outstanding Balance',
      '$0.00',
      'Balance Due Now',
      '$0.00',
    ]);
  });
});
