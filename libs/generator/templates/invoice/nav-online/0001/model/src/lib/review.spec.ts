import { expect, it } from 'vitest';

import { reviewInvoice } from '../index';

const noBreakSpace = '\u{A0}';
const draft = { template: 'invoice/nav-online/0001', currency: 'HUF' } as const;

it('calculates with the valid numbers and names all problems at once', () => {
  const { problems, amounts, dates } = reviewInvoice({
    ...draft,
    issueDate: '2027-03-09',
    dueDate: '2027-02-30',
    referenceNumber: 'TK-2027-51',
    items: [
      { unitCost: '735', quantity: '2', vatRate: '20' },
      { unitCost: 'x', vatCodeName: 'Margin scheme' },
    ],
  });

  expect(problems.map(({ path }) => path.join('.'))).toStrictEqual([
    'dueDate',
    'items.1.unitCost',
    'referenceNumber',
    'items.1.vatCodeName',
  ]);
  expect(amounts).toMatchObject({
    net: `1${noBreakSpace}470,00 HUF`,
    vat: '294,00 HUF',
    gross: `1${noBreakSpace}764,00 HUF`,
  });
  expect(dates).toStrictEqual({ issueDate: '2027.03.09.', dueDate: '', fulfilmentDate: '', period: '' });
});

it('has no problem with an empty invoice', () => {
  const { problems, amounts } = reviewInvoice(draft);

  expect(problems).toStrictEqual([]);
  expect(amounts).toMatchObject({ items: [], vatGroups: [], gross: '0,00 HUF' });
});
