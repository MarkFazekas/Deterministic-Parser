// cspell:ignore Sonntag Dezember -- an example of a German date

import { countDecimals, formatFixed, formatNumber } from '@generator/shared/model';
import Big from 'big.js';

import type { DateFormat, Language } from './settings';
import { type MonthNumber, wordings } from './wordings';

/** Prints a number with all its decimals, such as `1.249,5`. */
export function formatQuantity(value: string): string {
  return swapSeparators(formatNumber(new Big(value)));
}

/** Prints a number with a fixed number of decimals, such as `1.249,50`. */
export function formatDecimal(value: Big, decimals: number): string {
  return swapSeparators(formatFixed(value, decimals));
}

/** Prints the rate of the tax that was not charged. Unlike every other number it has a point, as in `27.0%`. */
export function formatNoteRate(rate: string): string {
  return `${new Big(rate).toFixed(Math.max(countDecimals(rate), 1))}%`;
}

/** Prints a day as `27. December 2026` or `27.12.2026`, and a missing one as nothing. */
export function formatDay(isoDate: string | undefined, format: DateFormat, language: Language): string {
  if (isoDate === undefined) {
    return '';
  }
  const { year, month, day } = readDate(isoDate);
  return format === 'DD.MM.YYYY'
    ? `${day}.${month}.${year}`
    : `${day.replace(/^0/, '')}. ${nameMonth(month, language)} ${year}`;
}

/** Prints when the payment was last changed, such as `December 27, 2026 09:05` or `Sonntag, 27. Dezember 2026, 09:05 Uhr`. */
export function formatMoment(isoDate: string | undefined, time: string, language: Language): string {
  const { join, oClock } = wordings[language].moment;
  const clock = time === '' ? '' : `${time}${oClock}`;
  return [isoDate === undefined ? '' : formatMomentDay(isoDate, language), clock]
    .filter((part) => part !== '')
    .join(join);
}

function formatMomentDay(isoDate: string, language: Language): string {
  const { year, month, day } = readDate(isoDate);
  const monthName = nameMonth(month, language);
  return language === 'en'
    ? `${monthName} ${day}, ${year}`
    : `${wordings.de.weekdays[findWeekday(isoDate)] ?? ''}, ${day}. ${monthName} ${year}`;
}

function readDate(isoDate: string): { year: string; month: MonthNumber; day: string } {
  const [year = '', month = '', day = ''] = isoDate.split('-', 3);
  return { year, month: month as MonthNumber, day };
}

function nameMonth(month: MonthNumber, language: Language): string {
  return wordings[language].months[month];
}

/** The days from the first of March to the first of each month, without whole weeks. */
const monthOffsets: Readonly<Record<MonthNumber, number>> = {
  '01': 5,
  '02': 1,
  '03': 0,
  '04': 3,
  '05': 5,
  '06': 1,
  '07': 3,
  '08': 6,
  '09': 2,
  '10': 4,
  '11': 0,
  '12': 2,
};

/** Counts the days since the last Sunday, in years that start in March, so that a leap day is their last day. */
function findWeekday(isoDate: string): string {
  const { year, month, day } = readDate(isoDate);
  const yearFromMarch = new Big(year).minus(['01', '02'].includes(month) ? 1 : 0);
  const countYears = (step: number): Big => yearFromMarch.div(step).round(0, Big.roundDown);
  const leapDays = countYears(4).minus(countYears(100)).plus(countYears(400));
  // The first of March of the year 0 was a Wednesday.
  const days = yearFromMarch.plus(leapDays).plus(monthOffsets[month]).plus(day).plus(2);
  return days.mod(7).toFixed();
}

function swapSeparators(number: string): string {
  return number.replaceAll(/[.,]/g, (separator) => (separator === ',' ? '.' : ','));
}
