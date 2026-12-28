import type { Problem } from '@generator/core/check-document';
import type { FieldLabels } from '@generator/shared';

import { nameField } from '../field-name';

const maxShown = 5;

/** Writes the problems of a document for people, one line for each, and only the number of those after the fifth. */
export function describeProblems(labels: FieldLabels, problems: readonly Problem[]): string[] {
  const lines = problems.slice(0, maxShown).map(({ path, message }) => {
    const name = nameField(labels, path);
    return name === '' ? message : `${name}: ${message}`;
  });
  const hidden = problems.length - lines.length;
  return hidden > 0 ? [...lines, `And ${String(hidden)} more.`] : lines;
}
