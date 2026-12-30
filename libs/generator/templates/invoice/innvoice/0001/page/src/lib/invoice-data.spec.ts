import { innvoice0001 } from '@generator/invoice-innvoice-0001-model';
import { expect, it } from 'vitest';

import { createInvoice, createItem, fromDocument, toDocument } from './invoice-data';

const start = createInvoice(new Date(2027, 2, 9, 23, 59));

it('makes a valid document of a new invoice, with the local date and without empty fields', () => {
  const document = toDocument(start);

  expect(document).toStrictEqual({
    template: 'invoice/innvoice/0001',
    currency: 'HUF',
    settings: { kind: 'invoice', paid: false },
    issueDate: '2027-03-09',
    items: [{}],
  });
  expect(innvoice0001.inputSchema.safeParse(document).success).toBe(true);
});

it('writes numbers in the format of the input document', () => {
  const items = [{ ...createItem(), quantity: ' 2. ', unitCost: '735,5', vatRate: '20,' }];
  const document = toDocument({ ...start, items });

  expect(document.items).toStrictEqual([{ quantity: '2', unitCost: '735.5', vatRate: '20' }]);
  expect(innvoice0001.inputSchema.safeParse(document).success).toBe(true);
});

it('leaves out of a proforma what the form hides there', () => {
  const settings = { kind: 'invoice', paid: true } as const;
  const invoice = { ...start, settings, proformaNumber: '630014', fulfilmentDate: '2027-02-16' };
  const proforma = toDocument({ ...invoice, settings: { kind: 'proforma', paid: true } });

  expect(toDocument(invoice)).toMatchObject({ settings, proformaNumber: '630014', fulfilmentDate: '2027-02-16' });
  expect(proforma.settings).toStrictEqual({ kind: 'proforma', paid: false });
  expect(proforma).not.toHaveProperty('proformaNumber');
  expect(proforma).not.toHaveProperty('fulfilmentDate');
});

it('leaves empty what a saved document leaves out, and keeps an empty item, because it is printed', () => {
  const saved = { template: 'invoice/innvoice/0001', currency: 'EUR' } as const;

  expect(fromDocument(saved)).toStrictEqual({ ...start, currency: 'EUR', issueDate: '', items: [] });
  expect(fromDocument({ ...saved, items: [{}] }).items).toStrictEqual([createItem()]);
});
