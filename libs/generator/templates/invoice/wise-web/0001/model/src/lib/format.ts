import Big from 'big.js';

/** Prints a number as Wise does in the item table: all its decimals, but no trailing zeros, such as `1,249.5`. */
export function formatNumber(value: Big): string {
  return groupThousands(value.toFixed());
}

/** Prints an amount of money with cents, such as `$ 4,994.14`. Wise prints zero without them: `$ 0`. */
export function formatMoney(amount: Big, symbol: string): string {
  const digits = amount.eq(0) ? '0' : amount.toFixed(2, Big.roundHalfUp);
  return `${symbol} ${groupThousands(digits)}`;
}

/** Turns `2026-12-27` into `27/12/2026`, and a missing date into nothing. */
export function formatDate(isoDate = ''): string {
  return isoDate.split('-').toReversed().join('/');
}

function groupThousands(digits: string): string {
  const [integer = '', ...decimals] = digits.split('.');
  // eslint-disable-next-line sonarjs/super-linear-regex -- the input schema limits the number of digits
  return [integer.replaceAll(/\B(?=(?:\d{3})+$)/g, ','), ...decimals].join('.');
}
