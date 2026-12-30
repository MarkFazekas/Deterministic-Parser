import { postalServices0001 } from '@generator/invoice-postal-services-0001-model';
import { expect, it } from 'vitest';

import { createDay, createInvoice, createItem, createOffice, fromDocument, toDocument } from './invoice-data';

const start = createInvoice(new Date(2027, 2, 9, 23, 59));

it('makes a valid document of a new invoice, with the local date and without empty fields', () => {
  const document = toDocument(start);

  expect(document).toStrictEqual({
    template: 'invoice/postal-services/0001',
    currency: 'HUF',
    issueDate: '2027-03-09',
    items: [{}],
    offices: [],
  });
  expect(postalServices0001.inputSchema.safeParse(document).success).toBe(true);
});

it('writes numbers in the format of the input document', () => {
  const document = toDocument({
    ...start,
    items: [{ ...createItem(), quantity: ' 2. ', unitPrice: '735,5', pricePer: ' 1000 ', vatRate: '20,' }],
    offices: [
      {
        ...createOffice(),
        name: 'Hill',
        grossAmount: '48,5',
        reducedGrossAmount: '48,',
        days: [{ ...createDay(), amount: '40,5' }],
      },
    ],
  });

  expect(document).toMatchObject({
    items: [{ quantity: '2', unitPrice: '735.5', pricePer: '1000', vatRate: '20' }],
    offices: [{ name: 'Hill', grossAmount: '48.5', reducedGrossAmount: '48', days: [{ amount: '40.5' }] }],
  });
  expect(postalServices0001.inputSchema.safeParse(document).success).toBe(true);
});

it('leaves empty what a saved document leaves out, and keeps an empty item, because it is printed', () => {
  const saved = { template: 'invoice/postal-services/0001', currency: 'EUR' } as const;

  expect(fromDocument(saved)).toStrictEqual({ ...start, currency: 'EUR', issueDate: '', items: [] });
  expect(fromDocument({ ...saved, items: [{}] }).items).toStrictEqual([createItem()]);
  expect(fromDocument({ ...saved, offices: [{}] }).offices).toStrictEqual([{ ...createOffice(), days: [] }]);
  expect(fromDocument({ ...saved, offices: [{ days: [{}] }] }).offices).toStrictEqual([createOffice()]);
});
