import type * as z from 'zod';

/** One reason why a document was not filled. */
export interface Problem {
  /** The keys and list positions that lead to the field; empty for the whole document. */
  readonly path: readonly PropertyKey[];
  readonly message: string;
}

/** Turns the findings of an input schema into problems, one for each field. */
export function toProblems(error: z.ZodError): Problem[] {
  return error.issues.flatMap((issue) =>
    issue.code === 'unrecognized_keys'
      ? issue.keys.map((key) => ({ path: [...issue.path, key], message: 'Unknown field' }))
      : { path: issue.path, message: issue.message },
  );
}
