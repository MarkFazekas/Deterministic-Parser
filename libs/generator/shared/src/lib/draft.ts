import type * as z from 'zod';

import type { FieldPath, FieldProblem } from './template-page';

/** An unfinished input document, as far as it can be read. */
export interface DraftReading<Input> {
  readonly problems: readonly FieldProblem[];
  /** The input as if every wrong value had been left out. */
  readonly input: Input;
}

/**
 * Reads a document that is still being filled in. Unlike the schema alone, which returns nothing for an invalid
 * document, one wrong value hides neither the other values nor their problems. Every field that can be wrong must have a
 * default or be optional.
 */
export function readDraft<Schema extends z.ZodType>(
  schema: Schema,
  draft: z.input<Schema>,
): DraftReading<z.output<Schema>> {
  const problems = schema.safeParse(draft).error?.issues ?? [];
  const wrongPaths = new Set(problems.map(({ path }) => writePath(path)));
  return { problems, input: schema.parse(leaveOut(draft, wrongPaths)) };
}

/** Copies a JSON value without the properties at the given paths. */
function leaveOut(value: unknown, wrongPaths: ReadonlySet<string>, path: FieldPath = []): unknown {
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

function writePath(path: FieldPath): string {
  return path.map(String).join('.');
}
