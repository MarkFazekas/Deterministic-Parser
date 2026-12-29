import type { ReadonlyFieldTree, ValidationError } from '@angular/forms/signals';
import type { FieldPath, FieldProblem } from '@generator/shared';

/**
 * Puts each problem of a document at its field. If the document leaves out unused rows of the items, `usedRows` has the
 * positions of the others in the form.
 */
export function placeProblems(
  root: ReadonlyFieldTree<unknown>,
  problems: readonly FieldProblem[],
  usedRows?: readonly number[],
): ValidationError.WithFieldTree[] {
  return problems.map(({ path, message }) => ({
    kind: 'document',
    message,
    // Every row of another list is part of the document.
    fieldTree: findField(root, path, path[0] === 'items' ? usedRows : undefined),
  }));
}

function findField(
  root: ReadonlyFieldTree<unknown>,
  path: FieldPath,
  usedRows: readonly number[] | undefined,
): ReadonlyFieldTree<unknown> {
  let field = root;
  for (const key of path) {
    const children = field as unknown as Readonly<Partial<Record<PropertyKey, ReadonlyFieldTree<unknown>>>>;
    const formKey = usedRows && typeof key === 'number' ? usedRows[key] : key;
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

/** Lists the fields of a form whose values need correction, also an unfinished date, which the data does not show. */
export function listErrors(form: ReadonlyFieldTree<unknown>): readonly FieldPath[] {
  return form()
    .errorSummary()
    .map(({ fieldTree }) => findPath(fieldTree));
}

/** Leads to the first field of a form whose value needs correction. */
export function focusFirstError(form: ReadonlyFieldTree<unknown>): void {
  focusField(form().errorSummary()[0]?.fieldTree);
}

/** Puts the focus into the control of a field, if there is one. */
export function focusField(field: ReadonlyFieldTree<unknown> | undefined): void {
  if (field === undefined) {
    return;
  }
  field().focusBoundControl();
  // Angular focuses the element around a Material checkbox, which cannot have the focus itself.
  const [binding] = field().formFieldBindings();
  if (binding?.element.contains(document.activeElement) === false) {
    binding.element.querySelector<HTMLInputElement>(':scope input')?.focus();
  }
}
