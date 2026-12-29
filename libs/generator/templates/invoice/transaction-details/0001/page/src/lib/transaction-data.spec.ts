import { transactionDetails0001 } from '@generator/invoice-transaction-details-0001-model';
import { describe, expect, it } from 'vitest';

import {
  createTransaction,
  fromDocument,
  type SavedTransaction,
  toDocument,
  type TransactionData,
} from './transaction-data';

const start = createTransaction(new Date(2027, 2, 9, 23, 59));

describe('a new document', () => {
  it('is valid, and has the local date and the settings of the original', () => {
    const document = toDocument(start);

    expect(document).toStrictEqual({
      template: 'invoice/transaction-details/0001',
      currency: 'USD',
      settings: { design: 'newest', pageName: 'Transaction details', purchaseTotal: 'negative', showZeroRows: true },
      transactionDate: '2027-03-09',
      items: [],
    });
    expect(transactionDetails0001.inputSchema.safeParse(document).success).toBe(true);
  });
});

describe('the document of a filled form', () => {
  it('has the numbers in its own format, and every step without its empty fields', () => {
    const data: TransactionData = {
      ...start,
      salesTax: '9,6',
      fee: ' 1.20 ',
      items: [{ productNumber: '20417', description: 'Course', unitCost: '12,5', quantity: '4.' }],
      activities: [
        { date: '2027-03-09', type: 'Payment', details: '', grossAmount: '7,5', feeAmount: ' 1 ' },
        { date: '', type: '', details: '', grossAmount: '', feeAmount: '' },
      ],
    };

    expect(toDocument(data)).toMatchObject({
      salesTax: '9.6',
      fee: '1.20',
      items: [{ productNumber: '20417', description: 'Course', unitCost: '12.5', quantity: '4' }],
      activities: [{ date: '2027-03-09', type: 'Payment', grossAmount: '7.5', feeAmount: '1' }, {}],
    });
  });
});

describe('the form of a saved document', () => {
  const smallest: SavedTransaction = { template: 'invoice/transaction-details/0001', currency: 'JPY' };

  it('leaves empty what the document leaves out, and has a row to type in', () => {
    expect(fromDocument(smallest)).toStrictEqual({ ...start, currency: 'JPY', transactionDate: '' });
  });

  it('completes the settings and the steps', () => {
    const data = fromDocument({ ...smallest, settings: { purchaseTotal: 'plain' }, activities: [{ type: 'Payment' }] });

    expect(data.settings).toStrictEqual({ ...start.settings, purchaseTotal: 'plain' });
    expect(data.activities).toStrictEqual([{ date: '', type: 'Payment', details: '', grossAmount: '', feeAmount: '' }]);
  });
});
