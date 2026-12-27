import type { ReadonlyFieldTree } from '@angular/forms/signals';

/** Finds the field of the form at a path of the document, whose list positions do not count unused item rows. */
export function findField(
  root: ReadonlyFieldTree<unknown>,
  path: readonly PropertyKey[],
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
