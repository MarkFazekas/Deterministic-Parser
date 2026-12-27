import * as z from 'zod';

import type { Failure } from './problem';
import { findTemplate } from './registry';

/** The JSON Schema of an input document, or the problem that there is no such template. */
export type InputSchemaOutcome = Failure | { readonly ok: true; readonly jsonSchema: object };

/** Describes the input document of a template, named as in `invoice/wise-web/0001`, as JSON Schema 2020-12. */
export function describeInput(templateName: string): InputSchemaOutcome {
  const found = findTemplate(templateName);
  // Of the input, not of the validated output, where the defaults are filled in and so every field is there.
  return found.ok ? { ok: true, jsonSchema: z.toJSONSchema(found.template.inputSchema, { io: 'input' }) } : found;
}
