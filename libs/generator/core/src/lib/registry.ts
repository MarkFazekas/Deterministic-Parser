import type { TemplateId } from './template-id';

const templates: readonly TemplateId[] = [];

/** Every template version the generator can fill. */
export function listTemplates(): readonly TemplateId[] {
  return templates;
}
