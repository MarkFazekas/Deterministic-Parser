import type Big from 'big.js';
import { describe, expect, it } from 'vitest';

import {
  countItemDecimals,
  countPrintedDecimals,
  type CurrencyCode,
  findVatProblems,
  formatDecimal,
  formatTotal,
  listCommentLines,
  listSellerNumbers,
  presentAmounts,
  presentDates,
  titleDocument,
} from '../index';

const emptyItem = { description: '', note: '', unit: '', quantity: '1', unitCost: '0', vatCode: '' };

function present(currency: CurrencyCode, items: readonly object[], decimals = countPrintedDecimals(currency)): unknown {
  return presentAmounts(
    { currency, items: items.map((item) => ({ ...emptyItem, ...item })) },
    decimals,
    (quantity: Big) => formatDecimal(quantity),
  );
}

describe('presentAmounts', () => {
  const items = [
    { quantity: '3', unit: 'pcs', unitCost: '1309.3375', vatRate: '20' },
    { quantity: '1.5', unitCost: '-2716.3', vatRate: '5' },
  ];

  it('rounds the rows of forints to whole ones and adds those', () => {
    expect(present('HUF', items)).toMatchObject({
      items: [
        { quantity: '3 pcs', unitCost: '1 309,3375 Ft', net: '3 928 Ft', gross: '4 714 Ft' },
        { quantity: '1,5', unitCost: '-2 716,3 Ft', net: '-4 074 Ft', gross: '-4 278 Ft' },
      ],
      net: '-146 Ft',
      vatGroups: [
        { name: '20% VAT:', vat: '786 Ft' },
        { name: '5% VAT:', vat: '-204 Ft' },
      ],
      total: '436 Ft',
    });
  });

  it('or to two decimals, and rounds each total once more', () => {
    expect(present('HUF', items, countItemDecimals('HUF'))).toMatchObject({
      items: [
        { net: '3 928,01 Ft', gross: '4 713,61 Ft' },
        { net: '-4 074,45 Ft', gross: '-4 278,17 Ft' },
      ],
      net: '-146 Ft',
      total: '435 Ft',
    });
  });

  it('prints each amount of a row in the given format', () => {
    const input = { currency: 'HUF', items: items.map((item) => ({ ...emptyItem, ...item })) } as const;

    expect(presentAmounts(input, 2, formatDecimal, formatTotal)).toMatchObject({
      items: [
        { unitCost: '1 309 Ft', net: '3 928 Ft', gross: '4 714 Ft' },
        { unitCost: '-2 716 Ft', net: '-4 074 Ft', gross: '-4 278 Ft' },
      ],
      total: '435 Ft',
    });
  });

  it('prints the decimals of the currency, and those of the price', () => {
    expect(present('EUR', [{ unitCost: '7.125', vatCode: ' NTX' }, { unitCost: '3' }])).toMatchObject({
      items: [{ unitCost: '7,125 €', net: '7,13 €', vatRate: ' NTX' }, { vatRate: '0%' }],
      vatGroups: [
        { name: '0% VAT:', vat: '0,00 €' },
        { name: 'NTX VAT:', vat: '0,00 €' },
      ],
      total: '10,13 €',
    });
  });

  it('prints nothing but zeros without items', () => {
    expect(present('CHF', [])).toStrictEqual({ items: [], vatGroups: [], net: '0,00 CHF', total: '0,00 CHF' });
  });
});

it('finds the items with a rate beside a code', () => {
  const items = [{ vatRate: '5' }, { vatCode: 'NTX' }, { vatCode: 'NTX', vatRate: '5' }];

  expect(findVatProblems(items.map((item) => ({ ...emptyItem, ...item })))).toStrictEqual([
    { path: ['items', 2, 'vatRate'], message: 'Must be left out when the item has a vatCode' },
  ]);
});

it('formats the dates and leaves out missing ones', () => {
  expect(presentDates({ issueDate: '2028-10-04' })).toStrictEqual({
    issueDate: '2028. 10. 04.',
    fulfilmentDate: '',
    dueDate: '',
  });
});

it('lists the filled numbers of the seller in their order', () => {
  const seller = {
    sellerTaxNumber: '00000014-0-00',
    sellerCompanyNumber: ' ',
    sellerEuVatNumber: '',
    bankAccount: '',
    iban: 'EX00',
    bankName: '',
    bankCode: '',
  };

  expect(listSellerNumbers(seller).map(({ label }) => label)).toStrictEqual(['VAT ID:', 'IBAN:']);
});

it('puts the earlier document before the comment', () => {
  expect(listCommentLines('After', 'RP-57', 'Wave.\r\n\nRow.\n')).toStrictEqual(['After RP-57', 'Wave.', '', 'Row.']);
  expect(listCommentLines('After', ' ', ' ')).toStrictEqual([]);
});

it('names the PDF by the seller, the title and the number', () => {
  expect(titleDocument('Invoice', { sellerName: 'Riverside', documentNumber: 'RP-57' })).toBe(
    'Riverside: Invoice RP-57',
  );
  expect(titleDocument('Invoice', { sellerName: ' ', documentNumber: '' })).toBe('Invoice');
});
