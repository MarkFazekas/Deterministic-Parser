import type { Template } from '@generator/shared';

import { type Failure, toFailure } from './problem';

export type { Problem } from './problem';

/** The longest input file in UTF-16 units. Leaves room for a 5 MB logo, which is 7 million characters in Base64. */
export const maxFileLength = 10_000_000;

/** The title of the document that a template would make of the input, or every problem of the input. */
export type CheckOutcome = Failure | { readonly ok: true; readonly title: string };

/**
 * Validates a parsed JSON document with the given template. Apart from filling, so that the start page of the UI can
 * check a file without downloading the engine that fills templates.
 */
export function checkDocument(template: Template, document: unknown): CheckOutcome {
  const input = template.inputSchema.safeParse(document);
  return input.success ? { ok: true, title: template.present(input.data).title } : toFailure(input.error);
}
