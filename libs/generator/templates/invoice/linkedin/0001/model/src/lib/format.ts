/** Prints an ISO date such as `2027-03-09` as `3/9/2027`, and a missing date as nothing. */
export function formatShortDate(isoDate = ''): string {
  const [year = '', month = '', day = ''] = isoDate.split('-', 3).map((part) => part.replace(/^0/, ''));
  return isoDate === '' ? '' : `${month}/${day}/${year}`;
}
