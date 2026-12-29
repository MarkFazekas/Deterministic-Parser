import { expect, it } from 'vitest';

import { fillDocument } from '../index';

/** The lines of text that a reader sees; the values in these tests need no unescaping. */
function fillLines(document: object): string[] {
  const outcome = fillDocument(document);
  const html = outcome.ok ? outcome.html : JSON.stringify(outcome.problems);
  return html
    .slice(html.indexOf('<body>'))
    .replaceAll(/\s/g, (space) => (space === '\n' ? space : ' '))
    .split(/[<\n]/)
    .map((line) => line.slice(line.indexOf('>') + 1).trim())
    .filter((line) => line !== '');
}

it('prints every label and value of a Transaction Details document in reading order', () => {
  const document = {
    template: 'invoice/transaction-details/0001',
    currency: 'USD',
    settings: { showZeroRows: false },
    providerName: 'Example Pay',
    title: 'Payment sent to Brightwater Art School',
    transactionDate: '2027-03-09',
    transactionId: '00EXAMPLE00000001',
    transactionStatus: 'Completed',
    invoiceId: 'WEB-20417',
    billingAddress: 'Northfield Test Industries Inc.\n200 Sample Avenue',
    addressStatus: 'Confirmed',
    trackingNote: 'Add a tracking number.',
    activities: [{ date: '2027-03-09', type: 'Payment', details: 'Done', grossAmount: '64', feeAmount: '2' }],
    items: [{ productNumber: '20417', description: 'Course', unitCost: '32', quantity: '2' }],
    agreementNote: 'View the terms',
    cardResponses: 'Card check: passed',
    sellerName: 'Brightwater Art School',
    sellerWebsite: 'https://example.com',
    sellerEmail: 'hello@example.com',
    sellerPhone: '+1 555 0100',
    receiverStatus: 'Verified',
    helpNote: 'Ask Example Pay.',
    memo: 'Spring course',
  };

  expect(fillLines(document)).toStrictEqual([
    'Transaction details',
    'Payment sent to Brightwater Art School',
    'Date',
    '09 March 2027',
    'Transaction ID',
    '00EXAMPLE00000001',
    'Transaction status',
    'Completed',
    'Gross amount',
    '-$64,00 USD',
    'Invoice ID',
    'WEB-20417',
    'Billing address',
    'Northfield Test Industries Inc.',
    '200 Sample Avenue',
    'Confirmed',
    'Tracking Information',
    'Add a tracking number.',
    'Transaction Activity',
    'Date',
    'Type',
    'Details',
    'Gross amount',
    'Fee amount',
    'Net amount',
    '09 Mar 2027',
    'Payment',
    'Done',
    '-$64,00 USD',
    '-$2,00 USD',
    '-$66,00 USD',
    'Order details',
    'Item ID',
    'Item name',
    'Quantity',
    'Price',
    'Subtotal',
    'Item # 20417',
    'Course',
    '2',
    '$32,00 USD',
    '$64,00 USD',
    'Purchase Total',
    '$64,00 USD',
    'Amount details',
    'Item',
    'Subtotal',
    'Purchase Total',
    '-$64,00 USD',
    'Gross Amount',
    '-$64,00 USD',
    'Example Pay Transaction Fee',
    '$0,00 USD',
    'Net Amount',
    '-$64,00 USD',
    'View the terms',
    'Card and the Processor Response Details',
    'Card check: passed',
    'Customer details',
    'Contact information',
    'Brightwater Art School',
    'https://example.com',
    'hello@example.com',
    '+1 555 0100',
    'The receiver of this payment is Verified',
    'Need help?',
    'Ask Example Pay.',
    'Memo',
    'Spring course',
  ]);
});

it('prints the older version in the same order, without the parts that only the newer one has', () => {
  const document = {
    template: 'invoice/transaction-details/0002',
    currency: 'USD',
    title: 'Payment sent to Brightwater Art School',
    transactionId: '00EXAMPLE00000001',
    invoiceId: 'WEB-20417',
    billingAddress: '200 Sample Avenue',
    trackingNote: 'Add a tracking number.',
    items: [{ productNumber: '20417', description: 'Course', unitCost: '32', quantity: '2' }],
    sellerName: 'Brightwater Art School',
    sellerWebsite: 'https://example.com',
    receiverStatus: 'Verified',
    helpNote: 'Visit the Help Desk.',
    helpLink: 'Help Desk',
  };

  const lines = fillLines(document);

  expect(lines.slice(0, 13)).toStrictEqual([
    'Transaction details',
    'Payment sent to Brightwater Art School',
    'Transaction ID',
    '00EXAMPLE00000001',
    'Gross amount',
    '-$64,00 USD',
    'Invoice ID',
    'WEB-20417',
    'Billing address',
    '200 Sample Avenue',
    'Tracking Information',
    'Add a tracking number.',
    'Order details',
  ]);
  expect(lines.slice(-9)).toStrictEqual([
    'Customer details',
    'Contact information',
    'Brightwater Art School',
    'https://example.com',
    'The receiver of this payment is Verified',
    'Need help?',
    'Visit the',
    'Help Desk',
    '.',
  ]);
});

it('prints the oldest version with its number at the top, and what only it has', () => {
  const lines = fillLines({
    template: 'invoice/transaction-details/0003',
    currency: 'USD',
    title: 'Payment sent to Brightwater Art School',
    transactionDate: '2027-03-09',
    transactionId: '00EXAMPLE00000001',
    invoiceId: 'WEB-20417',
    shippingAddress: 'Northfield Test Industries Inc.\n200 Sample Avenue',
    items: [{ description: 'Course', unitCost: '32', quantity: '2' }],
    discount: '4',
    discountName: 'Spring sale',
    sellerName: 'Brightwater Art School',
    paidTo: 'pay@example.com',
    memo: 'Spring course',
  });

  expect(lines.slice(0, 9)).toStrictEqual([
    'Transaction details',
    '09 March 2027',
    '|',
    'Transaction ID: 00EXAMPLE00000001',
    'Payment sent to Brightwater Art School',
    'Gross amount',
    '-$60,00 USD',
    'Shipping address',
    'Northfield Test Industries Inc.',
  ]);
  expect(lines).toContain('(Spring sale)');
  expect(lines.slice(-8)).toStrictEqual([
    'Invoice ID',
    'WEB-20417',
    'Contact information',
    'Brightwater Art School',
    'Payment Sent to',
    'pay@example.com',
    'Memo',
    'Spring course',
  ]);
});
