import type { Currency } from '@generator/shared';
import Big from 'big.js';

import type { DateFormat, Rounding } from './settings';

/** Prints a number with all its decimals but no trailing zeros, such as `1,249.5`. */
export function formatNumber(value: Big): string {
  return groupThousands(value.toFixed());
}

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
  const formatFixed = (amount: Big): string => groupThousands(amount.toFixed(decimals, Big.roundHalfUp));
  return rounding === 'match-wise'
    ? {
        unitCost: formatNumber,
        lineAmount: formatNumber,
        total: (amount) => (fitsDecimals(amount, 0) ? formatNumber(amount) : formatFixed(amount)),
      }
    : {
        unitCost: (value) => (fitsDecimals(value, decimals) ? formatFixed(value) : formatNumber(value)),
        lineAmount: formatFixed,
        total: formatFixed,
      };
}

function fitsDecimals(value: Big, decimals: number): boolean {
  return value.round(decimals, Big.roundDown).eq(value);
}

const monthNames = {
  '01': 'Jan',
  '02': 'Feb',
  '03': 'Mar',
  '04': 'Apr',
  '05': 'May',
  '06': 'Jun',
  '07': 'Jul',
  '08': 'Aug',
  '09': 'Sep',
  '10': 'Oct',
  '11': 'Nov',
  '12': 'Dec',
};

/** Prints an ISO date such as `2026-12-27` in the chosen format, and a missing date as nothing. */
export function formatDate(isoDate: string | undefined, format: DateFormat): string {
  if (isoDate === undefined) {
    return '';
  }
  const [year = '', month = '', day = ''] = isoDate.split('-', 3);
  switch (format) {
    case 'DD/MM/YYYY': {
      return `${day}/${month}/${year}`;
    }
    case 'YYYY-MM-DD': {
      return isoDate;
    }
    case 'DD MMM YYYY': {
      return `${day} ${monthNames[month as keyof typeof monthNames]} ${year}`;
    }
  }
}

function groupThousands(digits: string): string {
  const [integer = '', ...decimals] = digits.split('.');
  // eslint-disable-next-line sonarjs/super-linear-regex -- the input schema limits the number of digits
  return [integer.replaceAll(/\B(?=(?:\d{3})+$)/g, ','), ...decimals].join('.');
}
