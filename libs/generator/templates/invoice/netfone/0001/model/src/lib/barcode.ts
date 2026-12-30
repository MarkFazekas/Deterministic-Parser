import Big from 'big.js';

/** What a barcode can hold: as many digits as fit into the space beside the seller. */
export const barcodeText = /^\d{0,26}$/;

/**
 * The bars and gaps of the values 0 to 105 of Code 128, in turn, each as wide as its digit says. In the code set C, a
 * value below 100 stands for two digits.
 */
const patterns = [
  '212222 222122 222221 121223 121322 131222 122213 122312 132212 221213 221312 231212 112232 122132 122231 113222',
  '123122 123221 223211 221132 221231 213212 223112 312131 311222 321122 321221 312212 322112 322211 212123 212321',
  '232121 111323 131123 131321 112313 132113 132311 211313 231113 231311 112133 112331 132131 113123 113321 133121',
  '313121 211331 231131 213113 213311 213131 311123 311321 331121 312113 312311 332111 314111 221411 431111 111224',
  '111422 121124 121421 141122 141221 112214 112412 122114 122411 142112 142211 241211 221114 413111 241112 134111',
  '111242 121142 121241 114212 124112 124211 411212 421112 421211 212141 214121 412121 111143 111341 131141 114113',
  '114311 411113 411311 113141 114131 311141 411131 211412 211214 211232',
]
  .join(' ')
  .split(' ');
const startWithSetC = 105;
const changeToSetB = 100;
/** What stands for a 0 in the code set B, which has one value for each character. */
const zeroInSetB = 16;
const stop = '2331112';
/** The empty space that a reader needs at each side. */
const quietZone = 8;

/** A barcode as an SVG path of height 1, in which the thinnest bar has the width 1. */
interface Barcode {
  /** With the empty space at both sides. */
  readonly width: number;
  readonly path: string;
}

/** Draws digits in Code 128 as the originals do: in pairs, and the last digit alone if their number is odd. */
export function drawBarcode(digits: string): Barcode {
  const widths = `${encode(digits)
    .map((value) => patterns[value] ?? '')
    .join('')}${stop}`;
  const bars: string[] = [];
  let position = quietZone;
  for (let index = 0; index < widths.length; index += 1) {
    const width = readNumber(widths.charAt(index));
    if (index % 2 === 0) {
      bars.push(`M${String(position)} 0h${String(width)}v1h-${String(width)}z`);
    }
    position += width;
  }
  return { width: position + quietZone, path: bars.join('') };
}

/** Lists the values of a barcode with its start and its check value, but without its end. */
function encode(digits: string): number[] {
  const pairs = (digits.match(/\d{2}/g) ?? []).map((pair) => readNumber(pair));
  const lastDigit = digits.length % 2 === 1 ? [changeToSetB, zeroInSetB + readNumber(digits.slice(-1))] : [];
  const values = [startWithSetC, ...pairs, ...lastDigit];
  // The start counts once, and so does the value after it.
  let sum = startWithSetC;
  for (const [index, value] of values.entries()) {
    sum += index * value;
  }
  return [...values, sum % 103];
}

/** The rules of a model allow only Big.js to read a number. */
function readNumber(digits: string): number {
  return new Big(digits).toNumber();
}
