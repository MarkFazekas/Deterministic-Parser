import { cleanText } from './clean-text.ts';

/** A number of a text without its grouping and closing zeros, such as `1234.5`. */
export interface Amount {
  readonly value: string;
  /** Whether it has two decimals or more, groups of thousands, or a currency; not `1.4`, which is often a version. */
  readonly isMoney: boolean;
}

const span = /\d+(?:[ .,'’]\d+)*/g;
/** More pieces between spaces are a table, not a number. */
const mostPieces = 4;
const decimal = /^(\d+)[.,](\d{1,3})$/;
const grouped = /^\d{1,3}([ .,'’])\d{3}(?:\1\d{3})*(?:(?!\1)[.,]\d{1,3})?$/;
const unit = /^\s?(?:%|(?:px|pt|r?em|mm|cm|m?s|fr|deg|v[wh]|[kKM]B)\b)/;
const currencies = [...Intl.supportedValuesOf('currency'), 'Ft', 'kr', 'zł', String.raw`\p{Sc}`].join('|');
const currencyBefore = new RegExp(String.raw`(?:^|[^\p{L}])(?:${currencies})[ -]{0,2}$`, 'u');
const currencyAfter = new RegExp(String.raw`^ ?(?:${currencies})(?!\p{L})`, 'u');
/** How many characters beside a number can hold a currency. */
const reach = 6;

/** Finds the numbers of a text that can be amounts: no lengths, percentages, versions or parts of a name. */
export function findAmounts(text: string): Amount[] {
  const cleaned = cleanText(text).replaceAll(/(?<=\d)_(?=\d{3})/g, '');
  return cleaned
    .matchAll(span)
    .toArray()
    .flatMap(({ 0: numbers, index }) => {
      const end = index + numbers.length;
      const before = cleaned.slice(Math.max(0, index - reach), index);
      const after = cleaned.slice(end, end + reach);
      const hasCurrency = currencyBefore.test(before) || currencyAfter.test(after);
      const isAmount = !unit.test(after) && (hasCurrency || !isPart(numbers, before, after));
      return isAmount ? listRuns(numbers.split(' ')).flatMap((run) => readNumber(run, hasCurrency)) : [];
    });
}

/** Whether a number belongs to a version, a code or a colour. One with two decimals can stand in the name of a file. */
function isPart(numbers: string, before: string, after: string): boolean {
  return /[.,]\d\d$/.test(numbers)
    ? /(?:#|(?<!\p{L})v)$/iu.test(before) || /^(?:\p{L}|\.\d)/u.test(after)
    : /[\p{L}\d#][-.]?$/u.test(before) || /^[-.]?[\p{L}\d]/u.test(after);
}

/** Every run of neighbouring pieces, because nobody knows where an amount starts in `2 1 234,56`. */
function listRuns(pieces: readonly string[]): string[] {
  return pieces.flatMap((_, start) =>
    pieces
      .slice(start, start + mostPieces)
      .map((last, length) => [...pieces.slice(start, start + length), last].join(' ')),
  );
}

/** Reads `1.234` in both ways. */
function readNumber(text: string, hasCurrency: boolean): Amount[] {
  return /^\d+$/.test(text)
    ? [{ value: normalize(text, ''), isMoney: hasCurrency }]
    : [...readDecimal(text, hasCurrency), ...readGroups(text)];
}

function readDecimal(text: string, hasCurrency: boolean): Amount[] {
  const [, whole, fraction = ''] = decimal.exec(text) ?? [];
  return whole === undefined
    ? []
    : [{ value: normalize(whole, fraction), isMoney: hasCurrency || fraction.length > 1 }];
}

function readGroups(text: string): Amount[] {
  const separator = grouped.exec(text)?.[1];
  if (separator === undefined) {
    return [];
  }
  const [whole = '', fraction = ''] = text.replaceAll(separator, '').split(/[.,]/, 2);
  return [{ value: normalize(whole, fraction), isMoney: true }];
}

function normalize(whole: string, fraction: string): string {
  const number = `${whole.replace(/^0+(?=\d)/, '')}.${fraction}`;
  return trimEnd(number);
}

/** Without closing zeros behind the point. */
function trimEnd(number: string): string {
  let end = number.length;
  while (number.charAt(end - 1) === '0') {
    end -= 1;
  }
  return number.slice(0, number.charAt(end - 1) === '.' ? end - 1 : end);
}
