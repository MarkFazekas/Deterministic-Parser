import { expect, it } from 'vitest';

import { reviewInvoice } from '../index';

const draft = { template: 'invoice/billingo/0001', currency: 'HUF' } as const;

it('calculates with the valid numbers and names all problems at once', () => {
  const { problems, amounts, dates } = reviewInvoice({
    ...draft,
    settings: { kind: 'proforma', electronic: true },
    referenceNumber: 'RP-P-57',
    issueDate: '2028-02-09',
    dueDate: '2028-02-30',
    items: [{ unitCost: '428', quantity: '3', vatRate: '20' }, { unitCost: 'x' }, { vatCode: 'NTX', vatRate: '5' }],
  });

  expect(problems.map(({ path }) => path.join('.'))).toStrictEqual([
    'dueDate',
    'items.1.unitCost',
    'settings.electronic',
    'referenceNumber',
    'items.2.vatRate',
  ]);
  expect(amounts).toMatchObject({ net: '1 284 Ft', total: '1 541 Ft' });
  expect(dates).toStrictEqual({ issueDate: '2028. 02. 09.', dueDate: '', fulfilmentDate: '' });
});

it('has no problem with an empty invoice', () => {
  const { problems, amounts } = reviewInvoice(draft);

  expect(problems).toStrictEqual([]);
  expect(amounts).toStrictEqual({ items: [], vatGroups: [], net: '0 Ft', total: '0 Ft' });
});
