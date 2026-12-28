import { wiseWeb0001 } from '@generator/invoice-wise-web-0001-model';
import { expect, it } from 'vitest';

import { checkDocument } from './check-document';

const invoice = { template: 'invoice/wise-web/0001', currency: 'USD' };

it('returns the title of a valid document', () => {
  expect(checkDocument(wiseWeb0001, { ...invoice, invoiceNumber: '7' })).toStrictEqual({
    ok: true,
    title: 'Invoice 7',
  });
});

it('returns every problem of an invalid one', () => {
  expect(checkDocument(wiseWeb0001, { ...invoice, currency: 'usd', colour: 'red' })).toMatchObject({
    ok: false,
    reason: 'invalid-input',
    problems: [{ path: ['currency'] }, { path: ['colour'], message: 'Unknown field' }],
  });
});
