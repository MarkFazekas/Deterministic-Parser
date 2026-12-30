import { writeWholeInWords } from '@generator/shared/model';
import type Big from 'big.js';

/** Writes a rounded amount in words, with its decimals as a fraction: `minus twelve thousand and 50/100`. */
export function writeInWords(amount: Big, decimals: number): string {
  const size = amount.abs();
  const fraction = decimals === 0 ? '' : ` and ${size.toFixed(decimals).slice(-decimals)}/1${'0'.repeat(decimals)}`;
  return `${amount.lt(0) ? 'minus ' : ''}${writeWholeInWords(size)}${fraction}`;
}
