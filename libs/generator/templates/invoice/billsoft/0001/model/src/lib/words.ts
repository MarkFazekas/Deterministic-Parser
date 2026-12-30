import { writeWholeInWords } from '@generator/shared/model';
import type Big from 'big.js';

/** Writes an amount that is not negative in words, with its decimals as a fraction: `Twelve thousand 50/100`. */
export function writeInWords(amount: Big, decimals: number): string {
  const words = writeWholeInWords(amount);
  // The original writes "00/100" also for a currency that prints no decimals.
  const parts = (decimals === 0 ? '' : amount.toFixed(decimals).slice(-decimals)).padEnd(2, '0');
  return `${words.charAt(0).toUpperCase()}${words.slice(1)} ${parts}/1${'0'.repeat(parts.length)}`;
}
