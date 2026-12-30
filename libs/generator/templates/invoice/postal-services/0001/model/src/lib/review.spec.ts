import { expect, it } from 'vitest';

import { reviewInvoice } from '../index';

const draft = { template: 'invoice/postal-services/0001', currency: 'HUF' } as const;

it('calculates with the valid numbers and names all problems at once', () => {
  const { problems, amounts } = reviewInvoice({
    ...draft,
    dueDate: '2027-02-30',
    items: [{ unitPrice: '735', quantity: '2', vatRate: '20' }, { unitPrice: 'x' }],
    offices: [{ grossAmount: '-3', days: [{ amount: '1470' }, { amount: '1,5' }] }],
  });

  expect(problems.map(({ path }) => path.join('.'))).toStrictEqual([
    'dueDate',
    'items.1.unitPrice',
    'offices.0.days.1.amount',
    'offices.0.grossAmount',
  ]);
  expect(amounts).toMatchObject({ total: { net: '1.470', vat: '294', gross: '1.764' }, officeTotal: '1.470' });
});

it('has no problem with an empty invoice', () => {
  const { problems, amounts } = reviewInvoice(draft);

  expect(problems).toStrictEqual([]);
  expect(amounts).toMatchObject({ items: [], vatGroups: [], offices: [], total: { gross: '0' }, officeTotal: '0' });
});
