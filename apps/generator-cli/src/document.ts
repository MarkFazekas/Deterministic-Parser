import { fillDocument, type Problem } from '@generator/core';

import { CliError, exitCodes } from './cli-error';

/** Leaves room for a 5 MB logo, which is 7 million characters in Base64. */
const maxLength = 10_000_000;

/** Reads the text of an input file as JSON. */
export function parseDocument(text: string): unknown {
  if (text.length > maxLength) {
    throw new CliError(exitCodes.invalidInput, `The file is longer than ${String(maxLength)} characters`);
  }
  try {
    return JSON.parse(text);
  } catch (error) {
    throw new CliError(exitCodes.invalidInput, `Not a JSON file: ${String(error)}`);
  }
}

/** Fills the template that a document names, or fails with one line for each problem. */
export function fillTemplate(document: unknown, options?: Parameters<typeof fillDocument>[1]): string {
  const outcome = fillDocument(document, options);
  if (!outcome.ok) {
    throw new CliError(exitCodes.invalidInput, outcome.problems.map((problem) => formatProblem(problem)).join('\n'));
  }
  return outcome.html;
}

/** Writes a problem as `items[0].unitCost: message`. */
function formatProblem({ path, message }: Problem): string {
  const field = path.map((key) => (typeof key === 'number' ? `[${String(key)}]` : `.${formatKey(String(key))}`));
  return `${field.join('').replace(/^\./, '') || 'document'}: ${message}`;
}

/** Quotes an unusual key, so that a hostile file cannot send control characters to the terminal. */
function formatKey(key: string): string {
  return /^\w+$/.test(key) ? key : JSON.stringify(key);
}
