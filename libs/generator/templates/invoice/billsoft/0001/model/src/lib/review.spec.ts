import { expect, it } from 'vitest';

import { reviewInvoice } from '../index';

const draft = { template: 'invoice/billsoft/0001', currency: 'HUF' } as const;

it('calculates with the valid numbers and names all problems at once', () => {
  const { problems, amounts } = reviewInvoice({
    ...draft,
    settings: { kind: 'proforma' },
    proformaNumber: 'P-63',
    dueDate: '2027-02-30',
    items: [{ unitCost: '735', quantity: '2', vatRate: '20' }, { unitCost: 'x' }],
  });

  expect(problems.map(({ path }) => path.join('.'))).toStrictEqual(['dueDate', 'items.1.unitCost', 'proformaNumber']);
  expect(amounts).toMatchObject({ total: { net: '1 470', vat: '294', gross: '1 764 Ft' } });
});

it('has no problem with an empty invoice', () => {
  const { problems, amounts } = reviewInvoice(draft);

  expect(problems).toStrictEqual([]);
  expect(amounts).toMatchObject({ items: [], vatGroups: [], total: { gross: '0 Ft' }, totalInWords: 'Zero 00/100' });
});
