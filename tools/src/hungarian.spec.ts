import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const smallO = '\u{151}';
const smallU = '\u{171}';
const largeU = '\u{170}';
// Not a word of any language.
const made = `x${smallO}x`;
const escaped = [
  String.raw`\u0151`,
  String.raw`\u{151}`,
  String.raw`\u{0151}`,
  String.raw`\U00000151`,
  String.raw`\N{LATIN SMALL LETTER O WITH DOUBLE ACUTE}`,
  String.raw`o\N{COMBINING DOUBLE ACUTE ACCENT}`,
  '&#337;',
  '&#x151;',
  '&#x0151;',
].map((letter) => `x${letter}x`);

describe('check-hungarian', () => {
  let folder = '';

  const check = async (name: string, text: string): Promise<string[]> => {
    const file = path.join(folder, name);
    writeFileSync(file, text);
    vi.spyOn(process, 'argv', 'get').mockReturnValue(['node', 'check-hungarian.ts', file, `${file}.deleted`]);
    const error = vi.spyOn(process.stderr, 'write').mockReturnValue(true);
    await import('./check-hungarian.ts');
    return error.mock.calls.flat().map(String);
  };

  beforeEach(() => {
    vi.resetModules();
    folder = mkdtempSync(path.join(tmpdir(), 'hungarian-'));
  });

  afterEach(() => {
    vi.restoreAllMocks();
    process.exitCode = undefined;
    rmSync(folder, { recursive: true });
  });

  it.each([made, made.toUpperCase(), made.normalize('NFD'), `x${smallU}`, `${largeU}x`, ...escaped])(
    'names the line with %s',
    async (word) => {
      const messages = await check('notes.md', `First\nA ${word} line\n`);

      expect(messages).toHaveLength(1);
      expect(messages[0]).toContain(`${path.join(folder, 'notes.md')}:2: `);
      expect(process.exitCode).toBe(1);
    },
  );

  it('names a file by its name', async () => {
    await expect(check(`${made}.pdf`, made)).resolves.toHaveLength(1);
  });

  it.each([
    ['hu.po', made],
    ['letters.ts', `the letters ${smallO} and "${smallU}", and other accents as in café`],
    ['picture.png', made],
    ['outlines.json', String.raw`"\u0151": "abc", \U000000e9x, "\u00e9x", &#233;x`],
  ])('accepts %s', async (name, text) => {
    await expect(check(name, text)).resolves.toStrictEqual([]);
    expect(process.exitCode).toBeUndefined();
  });
});
