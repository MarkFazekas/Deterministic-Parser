import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import { parseTemplateName } from '../scaffold/template-name.ts';

/** The layouts of each template version. A template without originals has an empty list. */
export type TemplateLayouts = Readonly<Record<string, readonly string[]>>;

/** Private, because an identifier is a part of the hash of an original. */
const listFile = 'template-layouts.json';

/** Reads which layouts a template copies, so that a later change is compared with them by itself. */
export function readTemplateLayouts(devLoopFolder: string): TemplateLayouts {
  const file = path.join(devLoopFolder, listFile);
  return existsSync(file) ? (JSON.parse(readFileSync(file, 'utf8')) as TemplateLayouts) : {};
}

/** Notes the layouts of a template instead of those it had. */
export function noteTemplateLayouts(devLoopFolder: string, template: string, layouts: readonly string[]): void {
  const { id } = parseTemplateName(template);
  const all = { ...readTemplateLayouts(devLoopFolder), [id]: layouts };
  writeFileSync(path.join(devLoopFolder, listFile), `${JSON.stringify(all, undefined, 2)}\n`);
}
