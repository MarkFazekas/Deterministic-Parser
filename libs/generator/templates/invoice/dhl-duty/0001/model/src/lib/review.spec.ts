import { expect, it } from 'vitest';

import { reviewInvoice } from '../index';

const draft = { template: 'invoice/dhl-duty/0001', currency: 'HUF' } as const;

it('calculates with the valid numbers and names all problems at once', () => {
  const { problems, amounts, dates } = reviewInvoice({
    ...draft,
    invoiceNumber: 'lmp',
    issueDate: '2027-04-27',
    dueDate: '2027-02-30',
    items: [{ unitCost: '735', quantity: '2', vatRate: '20' }, { unitCost: 'x' }],
    customsDuty: 'x',
    importVat: '630',
  });

  expect(problems.map(({ path }) => path.join('.'))).toStrictEqual([
    'invoiceNumber',
    'dueDate',
    'items.1.unitCost',
    'customsDuty',
  ]);
  expect(amounts).toMatchObject({ total: { gross: '1,764.00' }, publicCharges: '630.00', payable: '2,394.00' });
  expect(dates).toStrictEqual({ issueDate: '27/04/2027', supplyDate: '', dueDate: '' });
});
