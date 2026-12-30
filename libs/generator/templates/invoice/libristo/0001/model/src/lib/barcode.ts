/** What a barcode can hold: as many of these characters as fit into its space. */
export const barcodeText = /^[\dA-Z-]{0,14}$/;

/** The bars and gaps of the values 0 to 105 of Code 128, in turn, each as wide as its digit says. */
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
/** The characters of the code set B, which has one value for each. The template needs only a part of them. */
const characters = ' !"#$%&\'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ';
const startWithSetB = 104;
const stop = '2331112';
/** The empty space that a reader needs at each side. */
const quietZone = 10;

/** A barcode as an SVG path of height 1, in which the thinnest bar has the width 1. */
interface Barcode {
  /** With the empty space at both sides. */
  readonly width: number;
  readonly path: string;
}

/** Draws a text in Code 128 as the original does: every character by itself, also a digit. */
export function drawBarcode(text: string): Barcode {
  const widths = `${encode(text)
    .map((value) => patterns[value] ?? '')
    .join('')}${stop}`;
  const bars: string[] = [];
  let position = quietZone;
  for (const [index, digit] of widths.split('').entries()) {
    const width = '0123456789'.indexOf(digit);
    if (index % 2 === 0) {
      bars.push(`M${String(position)} 0h${String(width)}v1h-${String(width)}z`);
    }
    position += width;
  }
  return { width: position + quietZone, path: bars.join('') };
}

/** Lists the values of a barcode with its start and its check value, but without its end. */
function encode(text: string): number[] {
  const values = text.split('').map((character) => characters.indexOf(character));
  let sum = startWithSetB;
  for (const [index, value] of values.entries()) {
    sum += (index + 1) * value;
  }
  return [startWithSetB, ...values, sum % 103];
}
