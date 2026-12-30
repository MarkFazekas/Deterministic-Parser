import { expect, it } from 'vitest';

import { reviewInvoice } from '../index';

const draft = { template: 'invoice/tensoft/0001', currency: 'HUF' } as const;

it('calculates with the valid numbers and names all problems at once', () => {
  const { problems, amounts } = reviewInvoice({
    ...draft,
    dueDate: '2027-02-30',
    items: [{ unitCost: '735', quantity: '2', vatRate: '20' }, { unitCost: 'x' }],
  });

  expect(problems.map(({ path }) => path.join('.'))).toStrictEqual(['dueDate', 'items.1.unitCost']);
  expect(amounts).toMatchObject({ total: { net: '1,470.00', vat: '294.00' }, payable: '1,764.00 Ft' });
});

it('has no problem with an empty invoice', () => {
  const { problems, amounts } = reviewInvoice(draft);

  expect(problems).toStrictEqual([]);
  expect(amounts).toMatchObject({ items: [], vatGroups: [], payable: '0.00 Ft' });
});
