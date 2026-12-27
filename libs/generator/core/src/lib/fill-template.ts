import type { Template } from '@generator/shared';

import { type Failure, toFailure } from './problem';
import { renderDocument, type RenderOptions } from './render';

/** A complete HTML document, or every problem of the input. */
export type FillOutcome = Failure | { readonly ok: true; readonly html: string };

/**
 * Validates a parsed JSON document with the given template, calculates, and fills the template. For the UI, which has
 * the template of the open page and should not download the others.
 */
export function fillTemplate(template: Template, document: unknown, options: RenderOptions = {}): FillOutcome {
  const input = template.inputSchema.safeParse(document);
  return input.success
    ? { ok: true, html: renderDocument(template, template.present(input.data), options) }
    : toFailure(input.error);
}
