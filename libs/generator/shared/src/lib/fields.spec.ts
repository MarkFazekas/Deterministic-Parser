import { describe, expect, it } from 'vitest';
import type * as z from 'zod';

import { countDecimals, dateSchema, decimalSchema, textSchema } from '../model';

function messages(schema: z.ZodType, value: unknown): string[] {
  return schema.safeParse(value).error?.issues.map(({ message }) => message) ?? [];
}

describe('decimalSchema', () => {
  it.each(['0', '7', '999', '0.000001', '999.999999'])('accepts %j', (value) => {
    expect(messages(decimalSchema(3), value)).toStrictEqual([]);
  });

  it.each([
    [5, 'Must be a decimal number in quotes, such as "1249.50"'],
    ['1,0', 'Must be a number such as 1249.50, without sign or thousands separator'],
    ['-1', 'Must be a number such as 1249.50, without sign or thousands separator'],
    ['1e3', 'Must be a number such as 1249.50, without sign or thousands separator'],
    ['1000', 'Must have at most 3 digits before the point and 6 after it'],
    ['1.1234567', 'Must have at most 3 digits before the point and 6 after it'],
  ])('rejects %j and says why', (value, message) => {
    expect(messages(decimalSchema(3), value)).toStrictEqual([message]);
  });
});

describe('textSchema', () => {
  it('accepts every language, tabs and line breaks', () => {
    expect(messages(textSchema, 'é ő Ω Ж 😀\t1\r\n2')).toStrictEqual([]);
  });

  // eslint-disable-next-line unicorn/no-magic-escape-sequences -- the title of the test explains them
  it.each(['\0', '\u{1B}[31m', '\u{D800}'])('rejects %j, which HTML cannot carry', (value) => {
    expect(messages(textSchema, value)).toStrictEqual(['Must not contain control characters or broken Unicode']);
  });
});

describe('dateSchema', () => {
  it('accepts only an existing day in ISO form', () => {
    expect(messages(dateSchema, '2028-02-29')).toStrictEqual([]);
    expect(messages(dateSchema, '2026-02-29')).toStrictEqual(['Must be an existing date in the form "2026-12-27"']);
    expect(messages(dateSchema, '12/27/2026')).toStrictEqual(['Must be an existing date in the form "2026-12-27"']);
  });
});

describe('countDecimals', () => {
  it.each([
    ['5', 0],
    ['5.00', 0],
    ['5.550', 2],
    ['0.000001', 6],
  ])('counts no trailing zeros of %s', (value, count) => {
    expect(countDecimals(value)).toBe(count);
  });
});
