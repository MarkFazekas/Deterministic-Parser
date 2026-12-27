import type { ReadonlyFieldTree } from '@angular/forms/signals';
import type { FieldPath } from '@generator/shared';

/** Finds the field of the form at a path of the document, whose list positions do not count unused item rows. */
export function findField(
  root: ReadonlyFieldTree<unknown>,
  path: FieldPath,
  usedRows: readonly number[],
): ReadonlyFieldTree<unknown> {
  let field = root;
  for (const key of path) {
    const children = field as unknown as Readonly<Partial<Record<PropertyKey, ReadonlyFieldTree<unknown>>>>;
    const formKey = typeof key === 'number' ? usedRows[key] : key;
    // A problem of something that the form does not have belongs to the nearest field above it.
    field = children[formKey ?? ''] ?? field;
  }
  return field;
}

/** The way from the form to one of its fields. List positions are those of the rows that the user sees. */
export function findPath(field: ReadonlyFieldTree<unknown>): FieldPath {
  // Angular joins the name of the form and the keys with dots.
  const [, ...keys] = field().name().split('.');
  return keys.map((key) => (/^\d+$/.test(key) ? Number(key) : key));
}
