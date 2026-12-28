import { teachable0001 } from '@generator/invoice-teachable-0001-model';
import { expect, it } from 'vitest';

import { createReceipt, fromDocument, toDocument } from './receipt-data';

const start = createReceipt(new Date(2027, 2, 9, 23, 59));
const settings = { numberLabel: 'Order Number', schoolNameOnTop: true };

it('makes a valid document of a new receipt, without its empty fields', () => {
  const document = toDocument(start);

  expect(document).toStrictEqual({
    template: 'invoice/teachable/0001',
    currency: 'USD',
    settings,
    purchaseDate: '2027-03-09',
    issueDate: '2027-03-09',
  });
  expect(teachable0001.inputSchema.safeParse(document).success).toBe(true);
});

it('writes numbers in the format of the input document', () => {
  const typed = { ...start, price: '12,5', discount: ' 5 ', taxRate: '20.', reverseCharge: true };

  expect(toDocument(typed)).toMatchObject({ price: '12.5', discount: '5', taxRate: '20', reverseCharge: true });
});

it('leaves empty what a saved document leaves out, and completes the settings', () => {
  const saved = { template: 'invoice/teachable/0001', currency: 'JPY', settings: { schoolNameOnTop: false } } as const;

  expect(fromDocument(saved)).toStrictEqual({
    ...start,
    currency: 'JPY',
    purchaseDate: '',
    issueDate: '',
    settings: { ...settings, schoolNameOnTop: false },
  });
});
