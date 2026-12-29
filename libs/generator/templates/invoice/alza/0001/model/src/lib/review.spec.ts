import { expect, it } from 'vitest';

import { reviewInvoice } from '../index';

const draft = { template: 'invoice/alza/0001', currency: 'HUF' } as const;

it('calculates with the valid numbers and names all problems at once', () => {
  const { problems, amounts, dates } = reviewInvoice({
    ...draft,
    documentNumber: 'bird',
    issueDate: '2027-03-09',
    dueDate: '2027-02-30',
    originalInvoiceNumber: 'BIRD-27-0398',
    items: [
      { unitPrice: '8640', quantity: '3', vatRate: '20' },
      { unitPrice: 'x', quantity: '0' },
    ],
  });

  expect(problems.map(({ path }) => path.join('.'))).toStrictEqual([
    'documentNumber',
    'dueDate',
    'items.1.quantity',
    'items.1.unitPrice',
    'originalInvoiceNumber',
  ]);
  expect(amounts).toMatchObject({ total: '25 920,00', rounding: '0,00', payable: '25 920,00' });
  expect(dates).toMatchObject({ issueDate: '2027.03.09', dueDate: '' });
});

it('has no problem with an empty invoice', () => {
  const { problems, amounts } = reviewInvoice(draft);

  expect(problems).toStrictEqual([]);
  expect(amounts).toStrictEqual({ items: [], vatGroups: [], total: '0,00', rounding: '0,00', payable: '0,00' });
});
