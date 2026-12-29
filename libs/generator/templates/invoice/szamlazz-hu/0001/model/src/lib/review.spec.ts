import { expect, it } from 'vitest';

import { reviewInvoice } from '../index';

const draft = { template: 'invoice/szamlazz-hu/0001', currency: 'HUF' } as const;

it('calculates with the valid numbers and names all problems at once', () => {
  const { problems, amounts, dates } = reviewInvoice({
    ...draft,
    issueDate: '2027-03-09',
    dueDate: '2027-02-30',
    serviceName: 'EXAMPLE BILL',
    items: [
      { unitCost: '735', quantity: '2', vatRate: '20' },
      { unitCost: 'x', vatCodeName: 'Exempt from tax' },
    ],
  });

  expect(problems.map(({ path }) => path.join('.'))).toStrictEqual([
    'dueDate',
    'items.1.unitCost',
    'serviceName',
    'items.1.vatCodeName',
  ]);
  expect(amounts).toMatchObject({ net: '1 470', vat: '294', total: '1 764 Ft' });
  expect(dates).toStrictEqual({ issueDate: '2027.03.09.', dueDate: '', fulfilmentDate: '' });
});

it('has no problem with an empty invoice', () => {
  const { problems, amounts } = reviewInvoice(draft);

  expect(problems).toStrictEqual([]);
  expect(amounts).toMatchObject({ items: [], vatGroups: [], total: '0 Ft' });
});
