/**
 * Turns what people type into the number format of the input document: `12,5` from a keyboard without a point, and the
 * unfinished `12.` and `.5`. A comma before three digits stays an error, because it may separate thousands.
 */
export function readTypedNumber(text: string): string {
  return text
    .trim()
    .replace(/^(\d*),(\d{0,2}|\d{4,})$/, '$1.$2')
    .replace(/^0,(\d{3})$/, '0.$1')
    .replace(/^\.(?=\d)/, '0.')
    .replace(/^(\d+)\.$/, '$1');
}
