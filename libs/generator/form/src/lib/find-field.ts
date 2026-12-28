import type { ReadonlyFieldTree, ValidationError } from '@angular/forms/signals';
import type { FieldPath, FieldProblem } from '@generator/shared';

/** Puts each problem of a document at its field, whose list position in the document does not count unused item rows. */
export function placeProblems(
  root: ReadonlyFieldTree<unknown>,
  problems: readonly FieldProblem[],
  usedRows: readonly number[] = [],
): ValidationError.WithFieldTree[] {
  return problems.map(({ path, message }) => ({
    kind: 'document',
    message,
    fieldTree: findField(root, path, usedRows),
  }));
}

function findField(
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

/**
 * The way from the form to one of its fields. List positions are those of the rows that the user sees. The name of the
 * form must not contain a dot.
 */
export function findPath(field: ReadonlyFieldTree<unknown>): FieldPath {
  // Angular joins the name of the form and the keys with dots.
  const [, ...keys] = field().name().split('.');
  return keys.map((key) => (/^\d+$/.test(key) ? Number(key) : key));
}
