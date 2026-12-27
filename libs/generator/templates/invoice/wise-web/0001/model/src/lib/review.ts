import { logoSchema } from '@generator/shared/model';
import type * as z from 'zod';

import {
  fieldsSchema,
  findDiscountProblems,
  findPrecisionProblems,
  type InvoiceInput,
  type InvoiceProblem,
} from './input';
import { presentAmounts, presentDates, type PrintedAmounts, type PrintedDates } from './presentation';

/** An input document that is still being filled in: its texts, numbers and dates may be wrong. */
export type InvoiceDraft = z.input<typeof fieldsSchema>;

/** What a form shows beside an unfinished invoice. */
export interface InvoiceReview {
  readonly problems: readonly InvoiceProblem[];
  /** Calculated as if every wrong value had been left out. */
  readonly amounts: PrintedAmounts;
  readonly dates: PrintedDates;
}

/**
 * Checks an unfinished invoice and calculates what it can. Unlike the input schema, which returns nothing for an
 * invalid document, one wrong value hides neither the amounts nor the problems of other fields.
 */
export function reviewInvoice(draft: InvoiceDraft): InvoiceReview {
  const problems: readonly InvoiceProblem[] = fieldsSchema.safeParse(draft).error?.issues ?? [];
  const wrongPaths = new Set(problems.map(({ path }) => writePath(path)));
  const input = fieldsSchema.parse(leaveOut(draft, wrongPaths));
  return {
    problems: [...problems, ...findPrecisionProblems(input), ...findReliableDiscountProblems(input, problems)],
    amounts: presentAmounts(input),
    dates: presentDates(input),
  };
}

/** Says why a data URL cannot be the logo, or nothing if it can. Separate, because a large image takes time to check. */
export function reviewLogo(dataUrl: string): string | undefined {
  return logoSchema.safeParse(dataUrl).error?.issues[0]?.message;
}

/** Without a wrong item the subtotal is too small to compare anything with it. */
function findReliableDiscountProblems(input: InvoiceInput, problems: readonly InvoiceProblem[]): InvoiceProblem[] {
  return problems.some(({ path }) => path[0] === 'items') ? [] : findDiscountProblems(input);
}

/** Copies a JSON value without the properties at the given paths. */
function leaveOut(value: unknown, wrongPaths: ReadonlySet<string>, path: readonly PropertyKey[] = []): unknown {
  if (Array.isArray(value)) {
    return value.map((entry, index) => leaveOut(entry, wrongPaths, [...path, index]));
  }
  if (typeof value !== 'object' || value === null) {
    return value;
  }
  return Object.fromEntries(
    Object.entries(value)
      .filter(([key]) => !wrongPaths.has(writePath([...path, key])))
      .map(([key, entry]) => [key, leaveOut(entry, wrongPaths, [...path, key])]),
  );
}

function writePath(path: readonly PropertyKey[]): string {
  return path.map(String).join('.');
}
