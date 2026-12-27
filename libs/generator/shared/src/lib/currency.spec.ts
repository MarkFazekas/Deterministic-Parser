import { describe, expect, it } from 'vitest';

import { currencyCodes, getCurrency } from '../index';

describe('getCurrency', () => {
  it.each([
    { code: 'USD', decimals: 2, symbol: '$', longSymbol: 'US$' },
    { code: 'EUR', decimals: 2, symbol: '€', longSymbol: '€' },
    { code: 'JPY', decimals: 0, symbol: '¥', longSymbol: '¥' },
    { code: 'KWD', decimals: 3, symbol: undefined, longSymbol: undefined },
  ] as const)('knows $code', (currency) => {
    expect(getCurrency(currency.code)).toStrictEqual(currency);
  });
});

describe('currencyCodes', () => {
  it('lists the 151 currencies of the Wise invoice generator by code', () => {
    expect(currencyCodes).toHaveLength(151);
    expect(currencyCodes.every((code) => /^[A-Z]{3}$/.test(code))).toBe(true);
  });
});
