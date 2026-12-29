import { billsoft0001 } from '@generator/invoice-billsoft-0001-model';
import { expect, it } from 'vitest';

import { createInvoice, createItem, fromDocument, toDocument } from './invoice-data';

const start = createInvoice(new Date(2027, 2, 9, 23, 59));

it('makes a valid document of a new invoice, with the local date and without empty fields', () => {
  const document = toDocument(start);

  expect(document).toStrictEqual({
    template: 'invoice/billsoft/0001',
    currency: 'HUF',
    settings: { kind: 'invoice' },
    issueDate: '2027-03-09',
    items: [{}],
  });
  expect(billsoft0001.inputSchema.safeParse(document).success).toBe(true);
});

it('writes numbers in the format of the input document', () => {
  const items = [{ ...createItem(), quantity: ' 2. ', unitCost: '735,5', discountRate: '7,5', vatRate: '20,' }];
  const document = toDocument({ ...start, items });

  expect(document.items).toStrictEqual([{ quantity: '2', unitCost: '735.5', discountRate: '7.5', vatRate: '20' }]);
  expect(billsoft0001.inputSchema.safeParse(document).success).toBe(true);
});

it('leaves the paid proforma out of a proforma, where the form hides it', () => {
  const invoice = { ...start, proformaNumber: 'P-63' };

  expect(toDocument(invoice)).toMatchObject({ proformaNumber: 'P-63' });
  expect(toDocument({ ...invoice, settings: { kind: 'proforma' } })).not.toHaveProperty('proformaNumber');
});

it('leaves empty what a saved document leaves out, and keeps an empty item, because it is printed', () => {
  const saved = { template: 'invoice/billsoft/0001', currency: 'EUR' } as const;

  expect(fromDocument(saved)).toStrictEqual({ ...start, currency: 'EUR', issueDate: '', items: [] });
  expect(fromDocument({ ...saved, items: [{}] }).items).toStrictEqual([createItem()]);
});
