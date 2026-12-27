import { wiseClassic0001 } from '@generator/invoice-wise-classic-0001-model';
import { wiseWeb0001 } from '@generator/invoice-wise-web-0001-model';
import { formatTemplateId, type Template, type TemplateId } from '@generator/shared';

import type { Failure } from './problem';

const templates: readonly Template[] = [wiseClassic0001, wiseWeb0001];

/** Every template version the generator can fill. */
export function listTemplates(): readonly TemplateId[] {
  return templates.map(({ id }) => id);
}

/** Finds a template version by its written name, such as `invoice/wise-web/0001`. */
export function findTemplate(name: string): Failure | { readonly ok: true; readonly template: Template } {
  const template = templates.find(({ id }) => formatTemplateId(id) === name);
  if (template !== undefined) {
    return { ok: true, template };
  }
  const validNames = templates.map(({ id }) => formatTemplateId(id)).join(', ');
  const message = `Unknown template ${JSON.stringify(name)}. Valid templates: ${validNames}`;
  return { ok: false, reason: 'unknown-template', problems: [{ path: ['template'], message }] };
}
