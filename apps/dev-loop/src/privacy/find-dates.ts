// cspell:ignore marz -- a month without its accent

import { cleanText } from './clean-text.ts';

const languages = ['en', 'de', 'hu', 'fr', 'es', 'it', 'nl', 'pt', 'pl', 'cs', 'sv', 'da'];
/** The number of a month by its long and short name without accents and dots, such as `marz` from German. */
const months: ReadonlyMap<string, number> = new Map(
  languages.flatMap((language) => [...listMonths(language, 'long'), ...listMonths(language, 'short')]),
);

type Part = 'day' | 'month' | 'year';

/** The groups of a pattern are the three parts of a date. A number that can be both counts as day and as month. */
const patterns: readonly (readonly [form: RegExp, ...orders: (readonly [Part, Part, Part])[]])[] = [
  [/(?<!\d)((?:19|20)\d\d)[./-] ?(\d{1,2})[./-] ?(\d{1,2})(?!\d)/g, ['year', 'month', 'day']],
  [/(?<!\d)((?:19|20)\d\d)(\d\d)(\d\d)(?!\d)/g, ['year', 'month', 'day']],
  [
    /(?<![\d.])(\d{1,2})[./-] ?(\d{1,2})[./-] ?((?:19|20)?\d\d)(?!\.?\d)/g,
    ['day', 'month', 'year'],
    ['month', 'day', 'year'],
  ],
  // The words of a date without its punctuation, such as `23 de mayo de 2026`.
  [/(?<!\d)(\d{1,2}) (\p{L}{3,20}) (\d{4})(?!\d)/gu, ['day', 'month', 'year']],
  [/(?<!\p{L})(\p{L}{3,20}) (\d{1,2}) (\d{4})(?!\d)/gu, ['month', 'day', 'year']],
  [/(?<!\d)(\d{4}) (\p{L}{3,20}) (\d{1,2})(?!\d)/gu, ['year', 'month', 'day']],
];

/** Finds the dates of a text in any usual notation, as `2026-12-28`. One such as 02/03/2026 counts in both readings. */
export function findDates(text: string): string[] {
  const cleaned = cleanText(text).toLowerCase();
  const words = cleaned
    .replaceAll(/(?<=\d)(?:st|nd|rd|th)(?!\p{L})|(?<!\p{L})(?:de|of)(?!\p{L})/gu, ' ')
    .replaceAll(/[\s.,-]+/g, ' ');
  const dates = patterns.flatMap(([form, ...orders]) =>
    `${cleaned}\n${words}`
      .matchAll(form)
      .toArray()
      .flatMap(([, ...values]) => orders.map((order) => toDate(order, values))),
  );
  return [...new Set(dates.filter((date) => date !== undefined))];
}

function toDate(order: readonly Part[], values: readonly string[]): string | undefined {
  const [day = '', month = '', year = ''] = (['day', 'month', 'year'] as const).map(
    (part) => values[order.indexOf(part)],
  );
  const number = months.get(month) ?? Number(month);
  return isBetween(number, 12) && isBetween(Number(day), 31)
    ? `${year.padStart(4, '20')}-${String(number).padStart(2, '0')}-${day.padStart(2, '0')}`
    : undefined;
}

function isBetween(number: number, last: number): boolean {
  return number >= 1 && number <= last;
}

function listMonths(language: string, month: 'long' | 'short'): [name: string, number: number][] {
  const format = new Intl.DateTimeFormat(language, { day: 'numeric', month, year: 'numeric' });
  return Array.from({ length: 12 }, (_, index) => {
    const parts = format.formatToParts(new Date(2020, index, 1));
    const name = parts.find(({ type }) => type === 'month')?.value ?? '';
    return [cleanText(name).toLowerCase().replaceAll('.', ''), index + 1];
  });
}
