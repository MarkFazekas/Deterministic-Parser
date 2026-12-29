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

/** Prints an ISO date such as `2027-03-09` as `March 9, 2027`, and a missing date as nothing. */
export function formatLongDate(isoDate: string | undefined): string {
  if (isoDate === undefined) {
    return '';
  }
  const [year = '', month = '', day = ''] = isoDate.split('-', 3);
  return `${monthNames[month as keyof typeof monthNames]} ${day.replace(/^0/, '')}, ${year}`;
}
