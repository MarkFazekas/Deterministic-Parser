import { drawCode128 } from '@generator/shared/model';

/** What a barcode can hold: as many of these characters as fit into its space. */
export const barcodeText = /^[\dA-Z-]{0,14}$/;

/** The characters of the code set B, which has one value for each. The template needs only a part of them. */
const characters = ' !"#$%&\'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ';
const startWithSetB = 104;
/** The empty space that a reader needs at each side. */
const quietZone = 10;

/** Draws a text in Code 128 as the original does: every character by itself, also a digit. */
export function drawBarcode(text: string): ReturnType<typeof drawCode128> {
  return drawCode128(encode(text), quietZone);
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
