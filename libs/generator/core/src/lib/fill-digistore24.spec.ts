import { describe, expect, it } from 'vitest';

import { fillDocument } from '../index';

const minimal = { template: 'invoice/digistore24/0001', currency: 'USD' };
const creditNote = { invoiceKind: 'credit-note' };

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

const tableHeader = ['Product', 'Unit price', 'Quantity', 'Total price'];

describe('a filled Digistore24 document', () => {
  it('prints every label and value in reading order', () => {
    const document = {
      ...minimal,
      settings: creditNote,
      sellerName: 'Brightwater Courses Ltd',
      sellerAddress: '14 Example Street\nSample City',
      sellerEmail: 'help@brightwater.example.com',
      sellerTaxIds: 'VAT ID 1\nVAT ID 2',
      sellerWebsite: 'www.brightwater.example.com',
      clientName: 'Northfield Test Industries Inc.',
      clientAddress: 'Alex Sample\n200 Sample Avenue',
      invoiceNumber: 'CN-1',
      orderNumber: 'ORDER-1',
      customerNumber: 'CUSTOMER-1',
      originalInvoiceNumber: 'INV-1',
      issueDate: '2027-03-14',
      items: [{ productNumber: '100234', description: 'Course', unitCost: '50', quantity: '2' }],
      discountRate: '10',
      taxCountry: 'Sampleland',
      taxRate: '20',
      serviceDate: '2027-03-15',
      taxNote: 'Tax note.',
      paymentConditions: 'A refund',
      paymentNote: 'Payment note.',
      notes: 'Last note.',
    };

    expect(fillLines(document)).toStrictEqual([
      'Brightwater Courses Ltd',
      '14 Example Street',
      'Sample City',
      'Brightwater Courses Ltd • 14 Example Street • Sample City',
      'Northfield Test Industries Inc.',
      'Alex Sample',
      '200 Sample Avenue',
      'Credit note due to cancellation',
      'Credit note no.: CN-1',
      'Order no: ORDER-1',
      'Customer no: CUSTOMER-1',
      'Original invoice no: INV-1',
      '03/14/2027',
      ...tableHeader,
      '100234',
      'Course',
      'USD -50.00',
      '2',
      'USD -100.00',
      'Discount',
      '-10%',
      'USD 10.00',
      'Credit note amount (net):',
      'USD -90.00',
      'VAT Sampleland (20%):',
      'USD -18.00',
      'Payout amount:',
      'USD -108.00',
      'Date of service performance: 03/15/2027',
      'Tax note.',
      'You have agreed to the following payment conditions: A refund',
      'Payment note.',
      'Last note.',
      'Brightwater Courses Ltd | 14 Example Street | Sample City | help@brightwater.example.com',
      'VAT ID 1 | VAT ID 2',
      'www.brightwater.example.com',
    ]);
  });

  it('drops the labels of blank fields', () => {
    const totals = ['Net sum:', 'USD 0.00', 'VAT (0%):', 'USD 0.00', 'Total sum:', 'USD 0.00'];

    expect(fillLines({ ...minimal, orderNumber: ' ', paymentConditions: '\n', discountCode: ' ' })).toStrictEqual([
      'Tax Invoice',
      'Invoice no:',
      ...tableHeader,
      ...totals,
    ]);
  });

  it('names the code of a discount', () => {
    const items = [{ unitCost: '50', quantity: '1' }];

    expect(fillLines({ ...minimal, items, discountCode: 'SAMPLE', discount: '5' })).toContain('Discount code "SAMPLE"');
  });
});
