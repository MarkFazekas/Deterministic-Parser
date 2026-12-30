import { expect, it } from 'vitest';

import { reviewInvoice } from '../index';

const draft = { template: 'invoice/yettel/0001', currency: 'HUF' } as const;

it('calculates with the valid numbers and names all problems at once', () => {
  const { problems, amounts } = reviewInvoice({
    ...draft,
    dueDate: '2027-02-30',
    previousBalance: '-3',
    sections: [{ items: [{ unitCost: '735', quantity: '2', vatRate: '20' }, { unitCost: 'x' }] }],
  });

  expect(problems.map(({ path }) => path.join('.'))).toStrictEqual([
    'dueDate',
    'sections.0.items.1.unitCost',
    'previousBalance',
  ]);
  expect(amounts).toMatchObject({ total: { net: '1470,00', vat: '294,00', gross: '1764,00' }, sign: 'Ft' });
});

it('has no problem with an empty invoice', () => {
  const { problems, amounts } = reviewInvoice(draft);

  expect(problems).toStrictEqual([]);
  expect(amounts).toMatchObject({ phones: [], vatGroups: [], payable: '0,00', closingBalance: '0,00' });
});
