import { expect, it } from 'vitest';

import { reviewInvoice } from '../index';

const draft = { template: 'invoice/libristo/0001', currency: 'HUF' } as const;

it('calculates with the valid numbers and names all problems at once', () => {
  const { problems, amounts } = reviewInvoice({
    ...draft,
    issueDate: '2027-02-30',
    items: [{ price: '735' }, { price: 'x' }],
  });

  expect(problems.map(({ path }) => path.join('.'))).toStrictEqual(['issueDate', 'items.1.price']);
  expect(amounts).toMatchObject({ total: { amount: '735,00', sign: 'Ft' }, paid: '-735,00 Ft' });
});

it('has no problem with an empty invoice', () => {
  const { problems, amounts } = reviewInvoice(draft);

  expect(problems).toStrictEqual([]);
  expect(amounts).toMatchObject({ items: [], extras: [], paid: '0,00 Ft', due: '0,00 Ft', vatTotal: '0,00 Ft' });
});

it('calculates although a value lacks the one that it needs', () => {
  const { problems, amounts } = reviewInvoice({ ...draft, vatCurrency: 'CZK', shippingMethod: 'Bicycle' });

  expect(problems.map(({ path }) => path.join('.'))).toStrictEqual(['vatCurrency', 'shippingMethod']);
  expect(amounts).toMatchObject({ vatTotal: '0,00 Ft' });
});
