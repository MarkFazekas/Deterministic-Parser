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

/** Prints an ISO date such as `2027-03-09` as the original does, `March 9th 2027`, and a missing date as nothing. */
export function formatLongDate(isoDate = ''): string {
  const [year = '', month = '', day = ''] = isoDate.split('-', 3);
  const dayNumber = day.replace(/^0/, '');
  return isoDate === ''
    ? ''
    : `${monthNames[month as keyof typeof monthNames]} ${dayNumber}${chooseEnding(dayNumber)} ${year}`;
}

/** The end of an ordinal number: 1st, 2nd and 3rd, also after 20 and 30, but 11th, 12th and 13th. */
function chooseEnding(day: string): string {
  if (/^1\d$/.test(day)) {
    return 'th';
  }
  const endings: Partial<Record<string, string>> = { '1': 'st', '2': 'nd', '3': 'rd' };
  return endings[day.slice(-1)] ?? 'th';
}
