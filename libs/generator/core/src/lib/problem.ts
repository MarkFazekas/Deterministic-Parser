import type * as z from 'zod';

/** One reason why a document was not filled. */
export interface Problem {
  /** The keys and list positions that lead to the field; empty for the whole document. */
  readonly path: readonly PropertyKey[];
  readonly message: string;
}

/** Why there is no result, with every problem found. */
export interface Failure {
  readonly ok: false;
  /** The kind of failure; `unknown-template` means that the fields could not be checked at all. */
  readonly reason: 'invalid-input' | 'unknown-template';
  readonly problems: readonly Problem[];
}

/** Turns the findings of an input schema into a failure with one problem for each field. */
export function toFailure(error: z.ZodError): Failure {
  const problems = error.issues.flatMap((issue) =>
    issue.code === 'unrecognized_keys'
      ? issue.keys.map((key) => ({ path: [...issue.path, key], message: 'Unknown field' }))
      : { path: issue.path, message: issue.message },
  );
  return { ok: false, reason: 'invalid-input', problems };
}
