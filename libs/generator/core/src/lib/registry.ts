import { wiseWeb0001 } from '@generator/invoice-wise-web-0001-model';
import { formatTemplateId, type Template, type TemplateId } from '@generator/shared';

const templates: readonly Template[] = [wiseWeb0001];

/** Every template version the generator can fill. */
export function listTemplates(): readonly TemplateId[] {
  return templates.map(({ id }) => id);
}

/** Finds a template version by its written name, such as `invoice/wise-web/0001`. */
export function findTemplate(name: string): Template | undefined {
  return templates.find(({ id }) => formatTemplateId(id) === name);
}
