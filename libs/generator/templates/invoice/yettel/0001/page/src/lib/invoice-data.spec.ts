import { yettel0001 } from '@generator/invoice-yettel-0001-model';
import { expect, it } from 'vitest';

import { createInvoice, createItem, createPayment, createSection, fromDocument, toDocument } from './invoice-data';

const start = createInvoice(new Date(2027, 2, 9, 23, 59));

it('makes a valid document of a new invoice, with the local date and without empty fields', () => {
  const document = toDocument(start);

  expect(document).toStrictEqual({
    template: 'invoice/yettel/0001',
    currency: 'HUF',
    issueDate: '2027-03-09',
    sections: [{ items: [{}] }],
    payments: [],
  });
  expect(yettel0001.inputSchema.safeParse(document).success).toBe(true);
});

it('writes numbers in the format of the input document, also a part of a month', () => {
  const items = [
    { ...createItem(), quantity: ' 2. ', unitCost: '735,5', vatRate: '20,' },
    { ...createItem(), quantity: '14/31' },
  ];
  const document = toDocument({
    ...start,
    sections: [{ ...createSection(), name: 'Tales', items }],
    previousBalance: '48,5',
    payments: [{ ...createPayment(), amount: '48,' }],
  });

  expect(document).toMatchObject({
    sections: [{ name: 'Tales', items: [{ quantity: '2', unitCost: '735.5', vatRate: '20' }, { quantity: '14/31' }] }],
    previousBalance: '48.5',
    payments: [{ amount: '48' }],
  });
  expect(yettel0001.inputSchema.safeParse(document).success).toBe(true);
});

it('leaves empty what a saved document leaves out, and keeps an empty item, because it is printed', () => {
  const saved = { template: 'invoice/yettel/0001', currency: 'EUR' } as const;

  expect(fromDocument(saved)).toStrictEqual({ ...start, currency: 'EUR', issueDate: '', sections: [] });
  expect(fromDocument({ ...saved, sections: [{ items: [{}] }] }).sections).toStrictEqual([createSection()]);
  expect(fromDocument({ ...saved, sections: [{}] }).sections).toStrictEqual([{ ...createSection(), items: [] }]);
  expect(fromDocument({ ...saved, payments: [{}] }).payments).toStrictEqual([createPayment()]);
});
