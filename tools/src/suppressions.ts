import { existsSync, readFileSync } from 'node:fs';

const reasonBeside = [
  // cspell and gitleaks obey these anywhere in a line.
  /\b(?:spell-?checker|c?spell)::?\s*(?:disable|ignore)/i,
  /gitleaks:allow/,
  /(?:^|\/[/*])[\s*]*(?:v8|c8|istanbul) ignore (?!stop\b)/,
];
// Prettier obeys only a comment without any other text.
const reasonAbove = /(?:^|\/[/*]|<!--|#)[\s*]*prettier-ignore(?!-end)/;
const reason = /\s--\s+(?:@preserve\s+)?\w/;
const commentStart = /^(?:\/[/*]|<!--|#).*\w/;
const commentEnd = /(?:\*\/|-->)$/;

/** Tells whether a line switches a check off without saying why, given the line above it. */
export function lacksReason(line: string, lineAbove: string): boolean {
  if (!reasonAbove.test(line)) {
    return reasonBeside.some((directive) => directive.test(line)) && !reason.test(line);
  }
  const above = lineAbove.trim();
  return reasonAbove.test(above) || !(commentStart.test(above) || commentEnd.test(above));
}

/** Lists the lines of the files that lack a reason, as `file:line`; a deleted file is skipped. */
export function findUnexplained(files: readonly string[]): string[] {
  return files
    .filter((file) => existsSync(file))
    .flatMap((file) => {
      const lines = readFileSync(file, 'utf8').split('\n');
      return lines
        .map((line, index) => (lacksReason(line, lines[index - 1] ?? '') ? `${file}:${String(index + 1)}` : ''))
        .filter((place) => place !== '');
    });
}
