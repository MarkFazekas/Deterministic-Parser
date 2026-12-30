import { existsSync, readFileSync } from 'node:fs';

/** `o` or `u` with a double acute, which only Hungarian has, beside another letter: alone they can be test data. */
const word = /[\p{L}\p{M}][OoUu]\u{30B}|[OoUu]\u{30B}\p{L}/u;
const doubleAcute = '\u{30B}';
const binaryFile = /\.(?:pdf|woff2|png|jpe?g)$/i;

/** Lists the lines with a word that can only be Hungarian, as `file:line`, or the file if its name has one. */
export function findHungarian(files: readonly string[]): string[] {
  return files
    .filter((file) => existsSync(file) && !file.endsWith('.po'))
    .flatMap((file) => {
      const lines = binaryFile.test(file) ? [] : readFileSync(file, 'utf8').split('\n');
      const places = lines.map((line, index) => (hasHungarian(line) ? `${file}:${String(index + 1)}` : ''));
      return [hasHungarian(file) ? file : '', ...places].filter((place) => place !== '');
    });
}

function hasHungarian(text: string): boolean {
  return word.test(decodeEscapes(text).normalize('NFD'));
}

/**
 * Takes back letters that are written as in JSON, Python, TypeScript or HTML, such as `\u00e9`, `\U000000e9` and `&#233;`.
 * Of the names that Python knows, such as `\N{LATIN SMALL LETTER E}`, only those of the two letters matter here.
 */
function decodeEscapes(text: string): string {
  return text
    .replaceAll(/\\U0{4}([\da-fA-F]{4})/g, (_, code: string) => toLetter(code, 16))
    .replaceAll(
      /\\N\{LATIN (?:SMALL|CAPITAL) LETTER ([OU]) WITH DOUBLE ACUTE\}/gi,
      (_, letter: string) => letter + doubleAcute,
    )
    .replaceAll(/\\N\{COMBINING DOUBLE ACUTE ACCENT\}/gi, () => doubleAcute)
    .replaceAll(/\\u(?:\{0*([\da-f]{1,4})\}|([\da-f]{4}))/gi, (_, short: string | undefined, long: string) =>
      toLetter(short ?? long, 16),
    )
    .replaceAll(/&#x0*([\da-f]{1,4});/gi, (_, code: string) => toLetter(code, 16))
    .replaceAll(/&#0*(\d{1,4});/g, (_, code: string) => toLetter(code, 10));
}

function toLetter(code: string, radix: number): string {
  return String.fromCodePoint(Number.parseInt(code, radix));
}
