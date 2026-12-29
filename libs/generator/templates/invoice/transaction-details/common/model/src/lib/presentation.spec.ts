import Big from 'big.js';
import { expect, it } from 'vitest';
import * as z from 'zod';

import {
  type CurrencyCode,
  formatMoney,
  formatPlainMoney,
  formatShortDate,
  itemSchema,
  labelTransactionId,
  paymentFields,
  presentItems,
  printTransactionDate,
} from '../index';

const noBreakSpace = '\u{A0}';

/** An amount with the spaces that it is printed with. */
function keepTogether(amount: string): string {
  return amount.replaceAll(' ', () => noBreakSpace);
}

it.each<{ currency: CurrencyCode; amount: string; printed: string }>([
  { currency: 'USD', amount: '-1234.5', printed: '-$1 234,50 USD' },
  { currency: 'JPY', amount: '1235', printed: '¥1 235 JPY' },
  { currency: 'KWD', amount: '1234.5', printed: '1 234,500 KWD' },
  { currency: 'USD', amount: '-0.001', printed: '$0,00 USD' },
])('prints $amount $currency as $printed', ({ currency, amount, printed }) => {
  expect(formatMoney(new Big(amount), currency)).toBe(keepTogether(printed));
});

it('prints an amount without a space between the thousands', () => {
  expect(formatPlainMoney(new Big('1234.5'), 'USD')).toBe(keepTogether('$1234,50 USD'));
});

it.each([
  { fields: {}, printed: '' },
  { fields: { transactionDate: '2027-03-09' }, printed: '09 March 2027' },
  { fields: { transactionTime: '00:30:00' }, printed: '12:30:00 AM' },
  {
    fields: { transactionDate: '2027-03-09', transactionTime: '14:05:09', timeZone: 'PST' },
    printed: '09 March 2027 at 2:05:09 PM PST',
  },
])('prints the date of $fields as "$printed"', ({ fields, printed }) => {
  expect(printTransactionDate({ timeZone: '', ...fields })).toBe(printed);
});

it('prints a short date, and a missing one as nothing', () => {
  expect(formatShortDate('2027-03-09')).toBe('09 Mar 2027');
  expect(formatShortDate(undefined)).toBe('');
});

it('names the transaction like an invoice if there is no invoice ID', () => {
  expect(labelTransactionId('WEB-20417')).toBe('Transaction ID');
  expect(labelTransactionId(' ')).toBe('Invoice ID');
});

it('prints items with their numbers, and a hyphen for a missing one', () => {
  const items = [
    { productNumber: '30551', description: 'Easel', unitCost: '1187.50', quantity: '1' },
    { productNumber: '', description: 'Paper', unitCost: '8.336', quantity: '2.5' },
  ];

  expect(presentItems(items, [new Big('1187.5')], 'USD')).toStrictEqual([
    {
      productNumber: 'Item # 30551',
      description: 'Easel',
      unitCost: keepTogether('$1 187,50 USD'),
      quantity: '1',
      amount: keepTogether('$1 187,50 USD'),
    },
    {
      productNumber: '-',
      description: 'Paper',
      unitCost: keepTogether('$8,34 USD'),
      quantity: '2,5',
      amount: keepTogether('$0,00 USD'),
    },
  ]);
});

it('needs only the currency, and fills in what is left out', () => {
  expect(z.strictObject(paymentFields).parse({ currency: 'USD' })).toMatchObject({ title: '', fee: '0' });
  expect(itemSchema.parse({})).toStrictEqual({ productNumber: '', description: '', unitCost: '0', quantity: '0' });
  expect(z.strictObject(paymentFields).safeParse({ currency: 'XXX' }).error?.issues).toMatchObject([
    { message: 'Must be the code of an active currency, such as "USD"' },
  ]);
});
