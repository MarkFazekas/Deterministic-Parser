import type { Currency } from '@generator/shared';
import { formatFixed, formatNumber } from '@generator/shared/model';
import Big from 'big.js';

import type { Rounding } from './settings';

/** Puts the symbol before formatted digits, as in `$ 24.90`, and a code that stands in for it after them. */
export function addCurrency(digits: string, symbol: string | undefined, { code }: Currency): string {
  return symbol === undefined ? `${digits} ${code}` : `${symbol} ${digits}`;
}

/** The number formats that depend on the rounding setting; none of them adds a currency. */
export interface AmountFormats {
  /** Never loses digits. */
  readonly unitCost: (value: Big) => string;
  readonly lineAmount: (amount: Big) => string;
  /** For everything below the table. */
  readonly total: (amount: Big) => string;
}

/** Chooses the formats of the original, which drop decimals that are zero, or those that always print the decimals. */
export function getAmountFormats(rounding: Rounding, { decimals }: Currency): AmountFormats {
  const formatAmount = (amount: Big): string => formatFixed(amount, decimals);
  return rounding === 'match-wise'
    ? {
        unitCost: formatNumber,
        lineAmount: formatNumber,
        total: (amount) => (fitsDecimals(amount, 0) ? formatNumber(amount) : formatAmount(amount)),
      }
    : {
        unitCost: (value) => (fitsDecimals(value, decimals) ? formatAmount(value) : formatNumber(value)),
        lineAmount: formatAmount,
        total: formatAmount,
      };
}

function fitsDecimals(value: Big, decimals: number): boolean {
  return value.round(decimals, Big.roundDown).eq(value);
}
