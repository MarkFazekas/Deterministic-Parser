import type { FieldLabels, FieldPath } from '@generator/shared';

/** Names a field as the form shows it, such as `Item 2, Unit cost`. A key that the form does not have is quoted. */
export function nameField(labels: FieldLabels, path: FieldPath): string {
  const names: string[] = [];
  let place = '';
  for (const key of path) {
    if (typeof key === 'number') {
      place += '[]';
      // It takes the place of the name of the list.
      names.pop();
      names.push(`${findLabel(labels, place) ?? 'Entry'} ${String(key + 1)}`);
    } else {
      place += place === '' ? String(key) : `.${String(key)}`;
      names.push(findLabel(labels, place) ?? `“${String(key)}”`);
    }
  }
  return names.join(', ');
}

/** Ignores what every object inherits, because a key of a loaded file can be `constructor`. */
function findLabel(labels: FieldLabels, place: string): string | undefined {
  return Object.hasOwn(labels, place) ? labels[place] : undefined;
}
