import { formatDate } from '@generator/shared/model';

const monthNames = [
  'January',
  'February',
  'March',
  'April',
  'May',
  'June',
  'July',
  'August',
  'September',
  'October',
  'November',
  'December',
];

/** Prints an ISO date such as `2027-03-09` as `March 9, 2027`, and a missing date as nothing. */
export function formatLongDate(isoDate = ''): string {
  return isoDate.replace(/^(\d{4})-(\d{2})-0?(\d+)$/, (_, year: string, month: string, day: string) => {
    const name = monthNames.find((_name, index) => String(index + 1).padStart(2, '0') === month) ?? '';
    return `${name} ${day}, ${year}`;
  });
}

/** Prints an ISO date such as `2027-03-09` as `3/9/2027`, and a missing date as nothing. */
export function formatShortDate(isoDate: string | undefined): string {
  return formatDate(isoDate, 'MM/DD/YYYY').replaceAll(/\b0(?=\d\/)/g, '');
}
