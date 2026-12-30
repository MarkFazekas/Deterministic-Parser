/** The characters of Code 39, in the order of their elements. `*` only starts and ends a barcode. */
const characters = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ-. $/+%*';

/** The nine elements of every character, bars and gaps in turn; 1 is a wide one. */
const elements = [
  '000110100 100100001 001100001 101100000 000110001 100110000 001110000 000100101 100100100 001100100',
  '100001001 001001001 101001000 000011001 100011000 001011000 000001101 100001100 001001100 000011100',
  '100000011 001000011 101000010 000010011 100010010 001010010 000000111 100000110 001000110 000010110',
  '110000001 011000001 111000000 010010001 110010000 011010000 010000101 110000100 011000100 010101000',
  '010100010 010001010 000101010 010010100',
]
  .join(' ')
  .split(' ');

/** What a barcode of Code 39 can hold: capital letters, digits, spaces and a few signs. */
export const code39Text = /^[\dA-Z\-. $/+%]*$/;

/** A barcode as an SVG path of height 1, in which the thinnest bar has the width 1. */
interface Barcode {
  readonly width: number;
  readonly path: string;
}

/** Draws Code 39 without a check digit, in which a wide element is twice as wide as a narrow one. */
export function drawCode39(text: string): Barcode {
  // Every character ends with a narrow gap.
  const sequence = `*${text}*`.replaceAll(/./g, (character) => `${elements[characters.indexOf(character)] ?? ''}0`);
  const bars: string[] = [];
  let position = 0;
  for (let index = 0; index < sequence.length; index += 1) {
    const width = sequence.charAt(index) === '1' ? 2 : 1;
    if (index % 2 === 0) {
      bars.push(`M${String(position)} 0h${String(width)}v1h-${String(width)}z`);
    }
    position += width;
  }
  return { width: position - 1, path: bars.join('') };
}
