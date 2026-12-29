import { existsSync, readFileSync } from 'node:fs';

/** `o` and `u` with a double acute, which only Hungarian has, beside another letter: alone they can be test data. */
const word = /\p{L}[\u{150}\u{151}\u{170}\u{171}]|[\u{150}\u{151}\u{170}\u{171}]\p{L}/u;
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
  return word.test(text.normalize('NFC'));
}
