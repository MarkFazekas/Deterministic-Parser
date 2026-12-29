import { expect, it } from 'vitest';

import { reviewInvoice } from '../index';

const draft = { template: 'invoice/innvoice/0001', currency: 'HUF' } as const;

it('calculates with the valid numbers and names all problems at once', () => {
  const { problems, amounts, dates } = reviewInvoice({
    ...draft,
    settings: { kind: 'proforma' },
    proformaNumber: '630014',
    issueDate: '2027-04-27',
    dueDate: '2027-02-30',
    items: [{ unitCost: '735', quantity: '2', vatRate: '20' }, { unitCost: 'x' }],
  });

  expect(problems.map(({ path }) => path.join('.'))).toStrictEqual(['dueDate', 'items.1.unitCost', 'proformaNumber']);
  expect(amounts).toMatchObject({ total: { net: '1 470 Ft', vat: '294 Ft', gross: '1 764 Ft' } });
  expect(dates).toStrictEqual({ issueDate: '2027.04.27.', fulfilmentDate: '', dueDate: '' });
});

it('has no problem with an empty invoice', () => {
  const { problems, amounts } = reviewInvoice(draft);

  expect(problems).toStrictEqual([]);
  expect(amounts).toMatchObject({ items: [], vatGroups: [], total: { gross: '0 Ft' }, totalInWords: 'zero' });
});
