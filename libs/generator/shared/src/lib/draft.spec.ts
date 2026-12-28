import { expect, it } from 'vitest';
import * as z from 'zod';

import { readDraft } from './draft';
import { decimalSchema } from './fields';

const amount = decimalSchema(3).default('0');
const schema = z.strictObject({ name: z.string(), amount, lines: z.array(z.strictObject({ amount })).default([]) });

it('returns the input of a valid document', () => {
  expect(readDraft(schema, { name: 'A', amount: '1' })).toStrictEqual({
    problems: [],
    input: { name: 'A', amount: '1', lines: [] },
  });
});

it('reads everything beside the wrong values, and keeps the entries of a list in their places', () => {
  const { problems, input } = readDraft(schema, { name: 'A', amount: 'x', lines: [{ amount: '-1' }, { amount: '2' }] });

  expect(problems.map(({ path }) => path)).toStrictEqual([['amount'], ['lines', 0, 'amount']]);
  expect(input).toStrictEqual({ name: 'A', amount: '0', lines: [{ amount: '0' }, { amount: '2' }] });
});
