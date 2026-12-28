import Big from 'big.js';

/** Prints a number with all its decimals but no trailing zeros, such as `1,249.5`. */
export function formatNumber(value: Big): string {
  return groupThousands(value.toFixed());
}

/** Prints a number with a fixed number of decimals, rounded half away from zero, such as `1,249.50`. */
export function formatFixed(value: Big, decimals: number): string {
  return groupThousands(value.toFixed(decimals, Big.roundHalfUp));
}

/** How dates can be printed. A template offers one of the formats with slashes at most, so that nobody mixes them up. */
export type DateFormat = 'DD/MM/YYYY' | 'MM/DD/YYYY' | 'YYYY-MM-DD' | 'DD MMM YYYY' | 'MMM D, YYYY';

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
  const parts = { YYYY: year, MMM: monthNames[month as keyof typeof monthNames], MM: month, DD: day };
  return format
    .replace(/\bD\b/, () => day.replace(/^0/, ''))
    .replaceAll(/YYYY|MMM|MM|DD/g, (part) => parts[part as keyof typeof parts]);
}

function groupThousands(digits: string): string {
  const [integer = '', ...decimals] = digits.split('.');
  // eslint-disable-next-line sonarjs/super-linear-regex -- the input schema limits the number of digits
  return [integer.replaceAll(/\B(?=(?:\d{3})+$)/g, ','), ...decimals].join('.');
}

// Trial.
