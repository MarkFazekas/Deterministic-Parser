import Big from 'big.js';
import * as z from 'zod';

/** A decimal number in a string, so that it stays exact, with up to 6 decimals. */
export function decimalSchema(maxIntegerDigits: number): z.ZodString {
  return z
    .string({ error: 'Must be a decimal number in quotes, such as "1249.50"' })
    .regex(/^(?:0|[1-9]\d*)(?:\.\d+)?$/, {
      error: 'Must be a number such as 1249.50, without sign or thousands separator',
      abort: true,
    })
    .regex(new RegExp(String.raw`^\d{1,${String(maxIntegerDigits)}}(?:\.\d{1,6})?$`), {
      error: `Must have at most ${String(maxIntegerDigits)} digits before the point and 6 after it`,
    });
}

/** HTML cannot carry control characters other than tabs and line breaks, nor half surrogate pairs. */
const forbiddenCharacter = /(?![\t\n\r])[\p{Cc}\p{Cs}]/u;

/** Free text. The search for one bad character needs no stack, unlike a pattern that repeats over a long text. */
export const textSchema = z
  .string({ error: 'Must be text in quotes' })
  .refine((text) => !forbiddenCharacter.test(text), {
    error: 'Must not contain control characters or broken Unicode',
  });

/** A day as in `2026-12-27`. */
export const dateSchema = z.iso.date({ error: 'Must be an existing date in the form "2026-12-27"' });

/** Counts the decimals of a decimal string without its trailing zeros. */
export function countDecimals(value: string): number {
  return new Big(value).toFixed().split('.', 2)[1]?.length ?? 0;
}
