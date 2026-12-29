import { expect, it } from 'vitest';

import { reviewInvoice } from '../index';

const draft = { template: 'invoice/billingo/0002', currency: 'HUF' } as const;

it('calculates with the valid numbers and names all problems at once', () => {
  const { problems, amounts, dates } = reviewInvoice({
    ...draft,
    settings: { kind: 'advance-invoice' },
    referenceNumber: 'RP-2028-409',
    issueDate: '2028-10-04',
    dueDate: '2028-10-32',
    items: [{ unitCost: '483.6', quantity: '3', vatRate: '20' }, { unitCost: 'x' }, { vatCode: 'NTX', vatRate: '5' }],
  });

  expect(problems.map(({ path }) => path.join('.'))).toStrictEqual([
    'dueDate',
    'items.1.unitCost',
    'referenceNumber',
    'items.2.vatRate',
  ]);
  expect(amounts).toMatchObject({ net: '1 451 Ft', total: '1 741 Ft' });
  expect(dates).toStrictEqual({ issueDate: '2028. 10. 04.', dueDate: '', fulfilmentDate: '' });
});
