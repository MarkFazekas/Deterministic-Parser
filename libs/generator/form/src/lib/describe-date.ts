/** Not from the browser, whose language must not matter. */
const months = [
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

/**
 * Says how a date prints and which day that is, such as `Prints as 11/02/2026 (11 February 2026)`, because a date field
 * shows day and month in the order of the browser. Returns nothing for a date that does not print.
 */
export function describeDate(isoDate: string, printed: string): string {
  if (printed === '') {
    return '';
  }
  const [year = '', month = '', day = ''] = isoDate.split('-', 3);
  return `Prints as ${printed} (${String(Number(day))} ${months[Number(month) - 1] ?? month} ${year})`;
}
