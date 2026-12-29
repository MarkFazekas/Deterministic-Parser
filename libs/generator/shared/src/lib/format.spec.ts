import Big from 'big.js';
import { describe, expect, it } from 'vitest';

import { currencyDecimals } from '../index';
import { formatDate, formatFixed, formatNumber } from '../model';

describe('numbers', () => {
  it.each([
    { value: '1249.50', plain: '1,249.5', fixed: '1,249.50' },
    { value: '1000000', plain: '1,000,000', fixed: '1,000,000.00' },
    { value: '10.555', plain: '10.555', fixed: '10.56' },
    { value: '-0.005', plain: '-0.005', fixed: '-0.01' },
    { value: '999', plain: '999', fixed: '999.00' },
  ])('prints $value without trailing zeros or with two decimals', ({ value, plain, fixed }) => {
    expect(formatNumber(new Big(value))).toBe(plain);
    expect(formatFixed(new Big(value), 2)).toBe(fixed);
  });

  it.each([
    { currency: 'JPY', value: '1234.5', printed: '1,235' },
    { currency: 'EUR', value: '1234.565', printed: '1,234.57' },
    { currency: 'KWD', value: '1234.5', printed: '1,234.500' },
    { currency: 'KWD', value: '-0.0005', printed: '-0.001' },
  ] as const)('prints $value with the decimals of $currency', ({ currency, value, printed }) => {
    expect(formatFixed(new Big(value), currencyDecimals[currency])).toBe(printed);
  });
});

describe('formatDate', () => {
  it.each([
    ['DD/MM/YYYY', '05/01/2027'],
    ['MM/DD/YYYY', '01/05/2027'],
    ['YYYY-MM-DD', '2027-01-05'],
    ['DD MMM YYYY', '05 Jan 2027'],
    ['MMM D, YYYY', 'Jan 5, 2027'],
  ] as const)('prints %s as %s', (format, printed) => {
    expect(formatDate('2027-01-05', format)).toBe(printed);
  });

  it('keeps both digits of a day without a leading zero', () => {
    expect(formatDate('2026-12-20', 'MMM D, YYYY')).toBe('Dec 20, 2026');
  });

  it('prints a missing date as nothing', () => {
    expect(formatDate(undefined, 'DD MMM YYYY')).toBe('');
  });
});
