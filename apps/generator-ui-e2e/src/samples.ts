import { globSync } from 'node:fs';
import path from 'node:path';

const templates = path.join(import.meta.dirname, '../../../libs/generator/templates');

/** The input files of all sample pairs of a template version, such as `invoice/wise-web/0001`. */
export function listSamples(template: string): string[] {
  return globSync(`${template}/samples/*/input.json`, { cwd: templates }).map((file) => path.join(templates, file));
}
