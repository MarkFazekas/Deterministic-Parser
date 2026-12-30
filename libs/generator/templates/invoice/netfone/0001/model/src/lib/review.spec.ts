import { expect, it } from 'vitest';

import { reviewInvoice } from '../index';

const draft = { template: 'invoice/netfone/0001', currency: 'HUF' } as const;

/** The one that does not break, which stands between the thousands. */
const space = '\u{A0}';

it('calculates with the valid numbers and names all problems at once', () => {
  const { problems, amounts } = reviewInvoice({
    ...draft,
    dueDate: '2027-02-30',
    sections: [
      { contractName: 'Night guide', items: [{ unitCost: '735', quantity: '2', vatRate: '20' }, { unitCost: 'x' }] },
    ],
  });

  expect(problems.map(({ path }) => path.join('.'))).toStrictEqual([
    'dueDate',
    'sections.0.items.1.unitCost',
    'sections.0.contractName',
  ]);
  expect(amounts).toMatchObject({ total: { net: `1${space}470`, vat: '294', gross: `1${space}764` }, sign: 'Ft' });
});

it('has no problem with an empty invoice', () => {
  const { problems, amounts } = reviewInvoice(draft);

  expect(problems).toStrictEqual([]);
  expect(amounts).toMatchObject({
    sections: [],
    rounding: '',
    vatGroups: [],
    total: { gross: '0' },
    totalInWords: 'zero',
  });
});
