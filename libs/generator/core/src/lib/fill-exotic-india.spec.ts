import { describe, expect, it } from 'vitest';

import { fillDocument } from '../index';

const minimal = { template: 'invoice/exotic-india/0001', currency: 'USD' };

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

const welcome = expect.stringMatching(
  /^We.+ve got your order! Your world is about to look a whole lot better\.$/,
) as string;

describe('a filled Exotic India invoice', () => {
  it('prints every label and value in reading order', () => {
    const document = {
      ...minimal,
      clientName: 'Casey Example',
      invoiceNumber: 'INV-1',
      issueDate: '2027-03-09',
      items: [
        { description: 'TST100: Teapot\nClay', unitCost: '12.35', quantity: '4' },
        { description: 'TST200: Tray', unitCost: '48', quantity: '1' },
      ],
      discount: '9',
      sellerAddress: 'Brightwater Widgets LLC\nSample City',
      billingAddress: 'Northfield Test Industries Inc.\nTest Springs',
    };

    expect(fillLines(document)).toStrictEqual([
      'Invoice',
      'Hey Casey Example,',
      welcome,
      'INVOICE NO. INV-1',
      'Mar 9, 2027',
      'ITEMS ORDERED',
      'TST100: Teapot',
      'Clay',
      'Quantity: 4',
      '$49.40',
      'TST200: Tray',
      'Quantity: 1',
      '$48',
      'Adjustments (Coupon)',
      '(-)$9',
      'Order Total',
      '$88.40',
      'EXPORTER ADDRESS',
      'Brightwater Widgets LLC',
      'Sample City',
      'BILLING ADDRESS',
      'Northfield Test Industries Inc.',
      'Test Springs',
    ]);
  });

  it('prints neither a greeting without a name nor blank details', () => {
    expect(fillLines({ ...minimal, clientName: ' ', items: [{ description: 'Teapot\n ' }] })).toStrictEqual([
      'Invoice',
      welcome,
      'INVOICE NO.',
      'ITEMS ORDERED',
      'Teapot',
      'Quantity: 0',
      '$0',
      'Order Total',
      '$0',
      'EXPORTER ADDRESS',
      'BILLING ADDRESS',
    ]);
  });
});
