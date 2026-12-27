import * as z from 'zod';

import { type FillOutcome, fillTemplate } from './fill-template';
import { toFailure } from './problem';
import { findTemplate } from './registry';
import type { RenderOptions } from './render';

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
  return found.ok ? fillTemplate(found.template, document, options) : found;
}
