import type { FieldProblem } from '@generator/shared';
import type * as z from 'zod';

import { statementInputSchema } from './input';
import { presentAmount, presentDate } from './presentation';

/** An input document that is still being filled in. Its required fields are there, but may be empty. */
export type StatementDraft = z.input<typeof statementInputSchema>;

/** What a form shows beside an unfinished statement. */
export interface StatementReview {
  readonly problems: readonly FieldProblem[];
  /** The values as printed; a wrong one is empty. */
  readonly printed: Readonly<Record<'generatedDate' | 'valueDate' | 'amount', string>>;
}

/** Checks an unfinished statement and formats what it can, although a value is wrong. */
export function reviewStatement(draft: StatementDraft): StatementReview {
  const problems = statementInputSchema.safeParse(draft).error?.issues ?? [];
  const isWrong = (field: keyof StatementDraft): boolean => problems.some(({ path }) => path[0] === field);
  return {
    problems: problems.map(({ path, message }) => ({
      path,
      // The format of a value does not help somebody who has not typed any.
      message: isEmpty(draft, path) ? 'Must not be empty' : message,
    })),
    printed: {
      generatedDate: isWrong('generatedDate') ? '' : presentDate(draft.generatedDate),
      valueDate: isWrong('valueDate') ? '' : presentDate(draft.valueDate),
      amount: isWrong('amount') ? '' : presentAmount(draft.amount, draft.currency),
    },
  };
}

function isEmpty(draft: StatementDraft, [field]: FieldProblem['path']): boolean {
  return (draft as Readonly<Partial<Record<PropertyKey, unknown>>>)[field ?? ''] === '';
}
