import { formatDate } from '@generator/shared/model';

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

/** Prints an ISO date such as `2027-03-09` as `09 March 2027`, and a missing one as nothing. */
export function formatLongDate(isoDate: string | undefined): string {
  if (isoDate === undefined) {
    return '';
  }
  const [year, month] = isoDate.split('-', 2);
  return [isoDate.slice(-2), monthNames[month as keyof typeof monthNames], year].join(' ');
}

/** Prints an ISO date such as `2027-03-09` as `09 Mar 2027`, and a missing one as nothing. */
export function formatShortDate(isoDate: string | undefined): string {
  return formatDate(isoDate, 'DD MMM YYYY');
}

const afternoonHours: Readonly<Record<string, string>> = {
  '12': '12',
  '13': '1',
  '14': '2',
  '15': '3',
  '16': '4',
  '17': '5',
  '18': '6',
  '19': '7',
  '20': '8',
  '21': '9',
  '22': '10',
  '23': '11',
};

/** Prints a time such as `14:05:09` as `2:05:09 PM`, and a missing one as nothing. */
export function formatTime(time: string | undefined): string {
  if (time === undefined) {
    return '';
  }
  const hour = time.slice(0, 2);
  const afternoonHour = afternoonHours[hour];
  const morningHour = hour === '00' ? '12' : hour.replace(/^0/, '');
  return `${afternoonHour ?? morningHour}${time.slice(2)} ${afternoonHour === undefined ? 'AM' : 'PM'}`;
}
