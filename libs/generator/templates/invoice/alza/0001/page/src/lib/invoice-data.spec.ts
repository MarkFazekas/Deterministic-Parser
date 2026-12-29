import { alza0001 } from '@generator/invoice-alza-0001-model';
import { expect, it } from 'vitest';

import { createErasureCode, createInvoice, createItem, createOffer, fromDocument, toDocument } from './invoice-data';

const start = createInvoice(new Date(2027, 2, 9, 23, 59));

it('makes a valid document of a new invoice, with the local date and without empty fields', () => {
  const document = toDocument(start);

  expect(document).toStrictEqual({
    template: 'invoice/alza/0001',
    currency: 'HUF',
    settings: { kind: 'invoice' },
    issueDate: '2027-03-09',
    items: [{}],
  });
  expect(alza0001.inputSchema.safeParse(document).success).toBe(true);
});

it('writes numbers in the format of the input document', () => {
  const items = [{ ...createItem(), quantity: ' 2. ', unitPrice: '-735,5', vatRate: '20,' }];
  const offers = [{ ...createOffer(), price: '940,5' }];
  const document = toDocument({ ...start, items, offers, erasureCodes: [createErasureCode()] });

  expect(document).toMatchObject({
    items: [{ quantity: '2', unitPrice: '-735.5', vatRate: '20' }],
    offers: [{ price: '940.5' }],
    erasureCodes: [{}],
  });
  expect(alza0001.inputSchema.safeParse(document).success).toBe(true);
});

it('leaves out what the form hides for the kind of document', () => {
  const both = {
    ...start,
    issueDate: '',
    items: [],
    iban: 'EX14',
    offers: [createOffer()],
    originalInvoiceNumber: 'BIRD-27-0398',
  };

  expect(toDocument(both)).toMatchObject({ iban: 'EX14' });
  expect(toDocument(both)).not.toHaveProperty('originalInvoiceNumber');

  const credit = toDocument({ ...both, settings: { kind: 'credit-note' } });

  expect(credit).toMatchObject({ originalInvoiceNumber: 'BIRD-27-0398' });
  expect(credit).not.toHaveProperty('iban');
  expect(credit).not.toHaveProperty('offers');
});

it('leaves empty what a saved document leaves out, and keeps an empty item, because it is printed', () => {
  const saved = { template: 'invoice/alza/0001', currency: 'EUR' } as const;

  expect(fromDocument(saved)).toStrictEqual({ ...start, currency: 'EUR', issueDate: '', items: [] });
  expect(fromDocument({ ...saved, items: [{}] }).items).toStrictEqual([createItem()]);
});
