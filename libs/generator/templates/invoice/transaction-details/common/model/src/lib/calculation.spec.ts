import { describe, expect, it } from 'vitest';

import { calculateAmounts, findDecimalProblems, findDiscountProblems } from '../index';

const nothing = {
  currency: 'USD' as const,
  items: [],
  salesTax: '0',
  shipping: '0',
  handling: '0',
  insurance: '0',
  discount: '0',
  fee: '0',
};

function calculate(fields: object): Record<string, string> {
  const { purchaseTotal, gross, net } = calculateAmounts({ ...nothing, ...fields });
  return { purchaseTotal: purchaseTotal.toFixed(), gross: gross.toFixed(), net: net.toFixed() };
}

describe('calculateAmounts', () => {
  it('rounds each item half away from zero before it adds them', () => {
    const items = [
      { unitCost: '0.125', quantity: '1' },
      { unitCost: '0.125', quantity: '1' },
    ];

    expect(calculate({ items, shipping: '2', discount: '1', fee: '0.5' })).toStrictEqual({
      purchaseTotal: '0.26',
      gross: '1.26',
      net: '1.76',
    });
  });

  it('takes the amount of a payment without items, if the version has one', () => {
    expect(calculate({ amount: '7' })).toStrictEqual({ purchaseTotal: '0', gross: '7', net: '7' });
    expect(calculate({})).toStrictEqual({ purchaseTotal: '0', gross: '0', net: '0' });
  });

  it('never makes a negative sum of a discount that is too large', () => {
    expect(calculate({ discount: '7', fee: '2' })).toMatchObject({ gross: '0', net: '2' });
  });
});

describe('the problems', () => {
  it('are amounts with more decimals than the currency', () => {
    const amounts = [
      { path: ['fee'], amount: '5.5' },
      { path: ['discount'], amount: '5' },
    ];

    expect(findDecimalProblems('USD', amounts)).toStrictEqual([]);
    expect(findDecimalProblems('JPY', amounts)).toStrictEqual([
      { path: ['fee'], message: 'Must not have more than 0 decimals, like every amount in JPY' },
    ]);
  });

  it('are a discount larger than what it is taken from', () => {
    expect(findDiscountProblems({ ...nothing, shipping: '2', discount: '2' })).toStrictEqual([]);
    expect(findDiscountProblems({ ...nothing, shipping: '2', discount: '2.01' })).toStrictEqual([
      { path: ['discount'], message: 'Must not be larger than what it is taken from, which is 2' },
    ]);
  });
});
