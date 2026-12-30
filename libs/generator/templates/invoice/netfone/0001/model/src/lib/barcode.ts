import { drawCode128 } from '@generator/shared/model';
import Big from 'big.js';

/** What a barcode can hold: as many digits as fit into the space beside the seller. */
export const barcodeText = /^\d{0,26}$/;

/** In the code set C, a value below 100 stands for two digits. */
const startWithSetC = 105;
const changeToSetB = 100;
/** What stands for a 0 in the code set B, which has one value for each character. */
const zeroInSetB = 16;
/** The empty space that a reader needs at each side. */
const quietZone = 8;

/** Draws digits in Code 128 as the originals do: in pairs, and the last digit alone if their number is odd. */
export function drawBarcode(digits: string): ReturnType<typeof drawCode128> {
  return drawCode128(encode(digits), quietZone);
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
