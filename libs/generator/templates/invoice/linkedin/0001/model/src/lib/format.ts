const monthNames = {
  '01': 'January',
  '02': 'February',
  '03': 'March',
  '04': 'April',
  '05': 'May',
  '06': 'June',
  '07': 'July',
  '08': 'August',
  '09': 'September',
  '10': 'October',
  '11': 'November',
  '12': 'December',
};

/** Prints an ISO date such as `2027-03-09` as `3/9/2027`, and a missing date as nothing. */
export function formatShortDate(isoDate = ''): string {
  const [year = '', month = '', day = ''] = isoDate.split('-', 3).map((part) => part.replace(/^0/, ''));
  return isoDate === '' ? '' : `${month}/${day}/${year}`;
}

/** Prints an ISO date such as `2027-03-09` as `March 9, 2027`, and a missing date as nothing. */
export function formatLongDate(isoDate = ''): string {
  const [year = '', month = '', day = ''] = isoDate.split('-', 3);
  return isoDate === '' ? '' : `${monthNames[month as keyof typeof monthNames]} ${day.replace(/^0/, '')}, ${year}`;
}
