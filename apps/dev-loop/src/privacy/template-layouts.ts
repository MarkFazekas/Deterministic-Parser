import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import { parseTemplateName } from '../scaffold/template-name.ts';

/** A template version, or a schema version without a template of the same name. */
export interface LayoutOwner {
  /** Such as `invoice/acme/0001`. */
  readonly id: string;
  readonly isSchema: boolean;
}

/** Private, because an identifier is a part of the hash of an original. */
const listFile = 'template-layouts.json';

/**
 * Reads which layouts each template or schema is for, by its name, so that a later change is compared with them by
 * itself. One without originals has an empty list. A name in `schemas` is that of a schema, the others are templates.
 */
export function readNotedLayouts(
  devLoopFolder: string,
  schemas: readonly string[],
): ReadonlyMap<string, readonly string[]> {
  const all = readAll(devLoopFolder);
  const noted = new Map(Object.entries(all));
  for (const id of schemas) {
    const layouts = all[keyOf({ id, isSchema: true })];
    noted.delete(id);
    if (layouts !== undefined) {
      noted.set(id, layouts);
    }
  }
  return noted;
}

/** Notes the layouts of a template or a schema instead of those it had. */
export function noteLayoutsOf(devLoopFolder: string, owner: LayoutOwner, layouts: readonly string[]): void {
  const all = { ...readAll(devLoopFolder), [keyOf(owner)]: layouts };
  writeFileSync(path.join(devLoopFolder, listFile), `${JSON.stringify(all, undefined, 2)}\n`);
}

function readAll(devLoopFolder: string): Readonly<Record<string, readonly string[]>> {
  const file = path.join(devLoopFolder, listFile);
  return existsSync(file) ? (JSON.parse(readFileSync(file, 'utf8')) as Record<string, readonly string[]>) : {};
}

/** Tells a schema from a template that gets the same name later, because its versions can be other designs. */
function keyOf({ id, isSchema }: LayoutOwner): string {
  return isSchema ? `schema ${parseTemplateName(id).id}` : parseTemplateName(id).id;
}
