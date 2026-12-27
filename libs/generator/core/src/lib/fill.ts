import * as z from 'zod';

import { type Problem, toProblems } from './problem';
import { findTemplate } from './registry';
import { renderDocument, type RenderOptions } from './render';

/** A complete HTML document, or every problem of the input. */
export type FillOutcome =
  { readonly ok: true; readonly html: string } | { readonly ok: false; readonly problems: readonly Problem[] };

/** The only part that all input documents share; the named template checks the rest. */
const envelopeSchema = z.looseObject({ template: z.string() });

/** Validates a parsed JSON document with the template it names, calculates, and fills the template. */
export function fillDocument(document: unknown, options: RenderOptions = {}): FillOutcome {
  const envelope = envelopeSchema.safeParse(document);
  if (!envelope.success) {
    return { ok: false, problems: toProblems(envelope.error) };
  }
  const template = findTemplate(envelope.data.template);
  if (template === undefined) {
    return { ok: false, problems: [{ path: ['template'], message: 'Unknown template' }] };
  }
  const input = template.inputSchema.safeParse(document);
  return input.success
    ? { ok: true, html: renderDocument(template, template.present(input.data), options) }
    : { ok: false, problems: toProblems(input.error) };
}
