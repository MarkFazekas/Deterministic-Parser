import type { Problem } from '@generator/core';

/** Writes each problem on its own line, as in `items[0].unitCost: message`. */
export function formatProblemsAsText(problems: readonly Problem[]): string {
  return problems.map((problem) => `${escapeControlCharacters(formatProblem(problem))}\n`).join('');
}

/** Writes `{"problems":[{"path":["items",0,"unitCost"],"message":"..."}]}` on one line. Scripts rely on this form. */
export function formatProblemsAsJson(problems: readonly Problem[]): string {
  const document = { problems: problems.map(({ path, message }) => ({ path, message })) };
  return `${escapeControlCharacters(JSON.stringify(document))}\n`;
}

function formatProblem({ path, message }: Problem): string {
  const field = path.map((key) => (typeof key === 'number' ? `[${String(key)}]` : `.${formatKey(String(key))}`));
  return `${field.join('').replace(/^\./, '') || 'document'}: ${message}`;
}

/** Quotes an unusual key, so that a dot or a bracket in it does not look like a part of the path. */
function formatKey(key: string): string {
  return /^\w+$/.test(key) ? key : JSON.stringify(key);
}

/** Keys and messages quote the file, which must not send commands to the terminal or break a line. */
function escapeControlCharacters(text: string): string {
  return text.replaceAll(/\p{Cc}/gu, (character) => {
    // Always one unit of UTF-16, as `\u` needs.
    const code = character.codePointAt(0)?.toString(16) ?? '';
    return String.raw`\u${code.padStart(4, '0')}`;
  });
}
