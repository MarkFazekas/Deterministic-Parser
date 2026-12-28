/** The day of the local time zone, unlike `toISOString`. */
export function toIsoDate(day: Date): string {
  const [year, month, date] = [day.getFullYear(), day.getMonth() + 1, day.getDate()].map(String);
  return [year?.padStart(4, '0'), month?.padStart(2, '0'), date?.padStart(2, '0')].join('-');
}
