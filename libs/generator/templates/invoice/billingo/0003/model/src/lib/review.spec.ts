import { expect, it } from 'vitest';

import { reviewInvoice } from '../index';

const draft = { template: 'invoice/billingo/0003', currency: 'HUF' } as const;

it('calculates with the valid numbers and names all problems at once', () => {
  const { problems, amounts, dates } = reviewInvoice({
    ...draft,
    issueDate: '2029-08-14',
    dueDate: '2029-08-32',
    items: [{ unitCost: '483.6', quantity: '3', vatRate: '20' }, { unitCost: 'x' }, { vatCode: 'NTX', vatRate: '5' }],
  });

  expect(problems.map(({ path }) => path.join('.'))).toStrictEqual(['dueDate', 'items.1.unitCost', 'items.2.vatRate']);
  expect(amounts).toMatchObject({ net: '1 451 Ft', total: '1 741 Ft' });
  expect(dates).toStrictEqual({ issueDate: '2029. 08. 14.', dueDate: '', fulfilmentDate: '' });
});
