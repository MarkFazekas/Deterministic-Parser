import * as z from 'zod';

import { type Failure, toFailure } from './problem';
import { findTemplate } from './registry';
import { renderDocument, type RenderOptions } from './render';

/** A complete HTML document, or every problem of the input. */
export type FillOutcome = Failure | { readonly ok: true; readonly html: string };

/** The only part that all input documents share; the named template checks the rest. */
const envelopeSchema = z.looseObject(
  { template: z.string({ error: 'Must be the name of a template, such as "invoice/wise-web/0001"' }) },
  { error: 'Must be an object in curly brackets' },
);

/** Validates a parsed JSON document with the template it names, calculates, and fills the template. */
export function fillDocument(document: unknown, options: RenderOptions = {}): FillOutcome {
  const envelope = envelopeSchema.safeParse(document);
  if (!envelope.success) {
    return toFailure(envelope.error);
  }
  const found = findTemplate(envelope.data.template);
  if (!found.ok) {
    return found;
  }
  const { template } = found;
  const input = template.inputSchema.safeParse(document);
  return input.success
    ? { ok: true, html: renderDocument(template, template.present(input.data), options) }
    : toFailure(input.error);
}
