import { elopage0001 } from '@generator/invoice-elopage-0001-model';
import { describe, expect, it } from 'vitest';

import { createInvoice, createItem, fromDocument, type SavedInvoice, toDocument } from './invoice-data';

const start = createInvoice(new Date(2026, 11, 27, 23, 59));

describe('a new invoice', () => {
  it('makes a valid document without its empty fields, with the local date and the settings of the original', () => {
    const document = toDocument(start);

    expect(document).toStrictEqual({
      template: 'invoice/elopage/0001',
      currency: 'EUR',
      settings: { language: 'en', dateFormat: 'D. MMMM YYYY', footer: true },
      kind: 'invoice',
      issueDate: '2026-12-27',
      items: [{ quantity: '1' }],
    });
    expect(elopage0001.inputSchema.safeParse(document).success).toBe(true);
  });
});

it('writes numbers in the format of the input document', () => {
  const items = [{ ...createItem(), unitCost: '12,5', quantity: '4.', discount: ' 5 ' }];

  expect(
    toDocument({ ...start, items, taxRate: '8,25', reverseChargeRate: '.5', reverseChargeAmount: '1,5' }),
  ).toMatchObject({
    items: [{ unitCost: '12.5', quantity: '4', discount: '5' }],
    taxRate: '8.25',
    reverseChargeRate: '0.5',
    reverseChargeAmount: '1.5',
  });
});

describe('the form of a saved document', () => {
  const smallest: SavedInvoice = { template: 'invoice/elopage/0001', currency: 'JPY' };

  it('leaves empty what the document leaves out', () => {
    expect(fromDocument(smallest)).toStrictEqual({ ...start, currency: 'JPY', issueDate: '', items: [] });
  });

  it('completes the settings and the items, and keeps an empty item, because it is printed', () => {
    const { settings, items } = fromDocument({ ...smallest, settings: { language: 'de' }, items: [{}] });

    expect(settings).toStrictEqual({ language: 'de', dateFormat: 'D. MMMM YYYY', footer: true });
    expect(items).toStrictEqual([{ ...createItem(), quantity: '' }]);
  });
});
