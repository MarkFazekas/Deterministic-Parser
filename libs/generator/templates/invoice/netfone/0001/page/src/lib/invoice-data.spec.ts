import { netfone0001 } from '@generator/invoice-netfone-0001-model';
import { expect, it } from 'vitest';

import { createInvoice, createItem, createSection, fromDocument, toDocument } from './invoice-data';

const start = createInvoice(new Date(2027, 2, 9, 23, 59));

it('makes a valid document of a new invoice, with the local date and without empty fields', () => {
  const document = toDocument(start);

  expect(document).toStrictEqual({
    template: 'invoice/netfone/0001',
    currency: 'HUF',
    settings: { resoldServices: true },
    issueDate: '2027-03-09',
    sections: [{ items: [{}] }],
  });
  expect(netfone0001.inputSchema.safeParse(document).success).toBe(true);
});

it('writes numbers in the format of the input document, also with a minus', () => {
  const items = [
    { ...createItem(), quantity: ' 2. ', unitCost: '-735,5', vatRate: '20,' },
    { ...createItem(), quantity: '-1', unitCost: '735,5', duration: '4:30' },
  ];
  const document = toDocument({ ...start, sections: [{ ...createSection(), name: 'Books', items }] });

  expect(document.sections).toStrictEqual([
    {
      name: 'Books',
      items: [
        { quantity: '2', unitCost: '-735.5', vatRate: '20' },
        { quantity: '-1', unitCost: '735.5', duration: '4:30' },
      ],
    },
  ]);
  expect(netfone0001.inputSchema.safeParse(document).success).toBe(true);
});

it('leaves empty what a saved document leaves out, and keeps an empty item, because it is printed', () => {
  const saved = { template: 'invoice/netfone/0001', currency: 'EUR' } as const;

  expect(fromDocument(saved)).toStrictEqual({ ...start, currency: 'EUR', issueDate: '', sections: [] });
  expect(fromDocument({ ...saved, sections: [{ items: [{}] }] }).sections).toStrictEqual([createSection()]);
  expect(fromDocument({ ...saved, sections: [{}] }).sections).toStrictEqual([{ ...createSection(), items: [] }]);
});
