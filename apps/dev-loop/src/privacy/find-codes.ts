/** Fewer digits than this, without the zeros at both ends, are too common to say anything. */
const minimumDigits = 5;
const enoughDigits = new RegExp(String.raw`(?:\d\D*){${String(minimumDigits)}}`);
/** Digits of a number that is written in groups which are not thousands, such as an account number. */
const minimumGroupedDigits = 7;
const longestGroup = 12;

const yearFirst = /(?<!\d)(?:19|20)\d\d([./-] ?)\d{1,2}\1\d{1,2}(?!\d)/g;
const yearLast = /(?<!\d)\d{1,2}([./-] ?)\d{1,2}\1(?:19|20)\d\d(?!\d)/g;
const hash = /(?<![\da-z])[\da-f]{32,}(?![\da-z])/gi;
const wholeNumber = /^\d+(?:[.,]\d{1,6})?$/;
const thousands = /^\d{1,3}(?:([ .,'’])\d{3})(?:\1\d{3})*(?:[.,]\d{1,6})?$/;
/** Digits that can be a month or a day say nothing. */
const monthOrDay = /^(?:19|20)\d\d(?:0[1-9]|1[0-2])(?:[0-2]\d|3[01])?$/;
const groups = /^\d{2,}([ ./-])\d{2,}(?:\1\d{2,})*$/;

/**
 * Adds the numbers and codes of a text without their separators and outer zeros. It does not matter what stands before
 * or after them. Dates are left out.
 */
export function findCodes(text: string, codes: Set<string>): void {
  // Most texts have too few digits, and the patterns below are slow.
  if (!enoughDigits.test(text)) {
    return;
  }
  const plain = text.replaceAll(yearFirst, ' ').replaceAll(yearLast, ' ').replaceAll(hash, ' ');
  for (const [span] of plain.matchAll(/\d+(?:[ .,'’/-]\d+)*/g)) {
    for (const part of listParts(span, /[ .,'’/-]/g)) {
      addNumber(part, codes);
    }
  }
  for (const [span] of plain.matchAll(/[\p{L}\d]+(?:[-/._][\p{L}\d]+)*/gu)) {
    const parts = /\p{L}/u.test(span) && enoughDigits.test(span) ? listParts(span, /[-/._]/g) : [];
    for (const part of parts) {
      addMixedCode(part, codes);
    }
  }
}

/** Every run of neighbouring pieces, because nobody knows where a number starts in `2 1 234,56`. */
function listParts(span: string, separator: RegExp): string[] {
  const separators = Array.from(span.matchAll(separator), ({ index }) => index);
  const ends = [...separators, span.length];
  return [0, ...separators.map((index) => index + 1)].flatMap((start, index) =>
    ends.slice(index, index + longestGroup).map((end) => span.slice(start, end)),
  );
}

function addNumber(part: string, codes: Set<string>): void {
  const digits = part.replaceAll(/\D/g, '');
  const isGrouped = groups.test(part) && digits.length >= minimumGroupedDigits;
  if (!isGrouped && [wholeNumber, thousands].every((form) => !form.test(part))) {
    return;
  }
  const [code = ''] = /[1-9](?:\d*[1-9])?/.exec(digits) ?? [];
  if (code.length >= minimumDigits && !monthOrDay.test(part)) {
    codes.add(code);
  }
}

function addMixedCode(part: string, codes: Set<string>): void {
  const code = part.replaceAll(/[^\p{L}\d]/gu, '').toLowerCase();
  const digits = code.replaceAll(/\D/g, '').replace(/^0+/, '');
  if (/\p{L}/u.test(code) && digits.length >= minimumDigits) {
    codes.add(code);
  }
}
