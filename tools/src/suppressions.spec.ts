import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { lacksReason } from './suppressions.ts';

describe('lacksReason', () => {
  it.each([
    '/* v8 ignore next */',
    '/* v8 ignore start -- @preserve */',
    '// cspell:disable-next-line',
    '// spell-checker:disable',
    '/* spellchecker: disable */',
    '<!-- cSpell:ignore abc -->',
    'key: value # gitleaks:allow',
    '/* prettier-ignore */',
    '# prettier-ignore',
    '<!-- prettier-ignore-start -->',
  ])('reports %s', (line) => {
    expect(lacksReason(line, 'code')).toBe(true);
  });

  it.each([
    '/* v8 ignore next -- @preserve the input is validated */',
    '/* v8 ignore stop */',
    '<!-- spell-checker:disable -- foreign names -->',
    '// The v8 ignore comment is explained here.',
    '<!-- prettier-ignore-end -->',
    'Run `prettier-ignore` never.',
  ])('accepts %s', (line) => {
    expect(lacksReason(line, 'code')).toBe(false);
  });

  it.each([
    ['// The table is easier to read.', '// prettier-ignore'],
    ['<!-- The table is easier to read. -->', '<!-- prettier-ignore -->'],
    ['   that is easier to read. */', '/* prettier-ignore */'],
  ])('takes the reason of Prettier from the comment above: %s', (lineAbove, line) => {
    expect(lacksReason(line, lineAbove)).toBe(false);
  });

  it('does not take another suppression for a reason', () => {
    expect(lacksReason('// prettier-ignore', '// prettier-ignore')).toBe(true);
  });
});

describe('check-suppressions', () => {
  let folder = '';

  beforeEach(() => {
    vi.resetModules();
    folder = mkdtempSync(path.join(tmpdir(), 'suppressions-'));
  });

  afterEach(() => {
    vi.restoreAllMocks();
    process.exitCode = undefined;
    rmSync(folder, { recursive: true });
  });

  it('names the file and line, and leaves TypeScript to ESLint', async () => {
    const files = ['style.css', 'code.ts', 'deleted.css'].map((file) => path.join(folder, file));
    const [style = '', code = ''] = files;
    writeFileSync(style, '.a {\n  /* prettier-ignore */\n  color: red;\n}\n');
    writeFileSync(code, '// prettier-ignore\n');
    vi.spyOn(process, 'argv', 'get').mockReturnValue(['node', 'check-suppressions.ts', ...files]);
    const error = vi.spyOn(process.stderr, 'write').mockReturnValue(true);

    await import('./check-suppressions.ts');

    expect(error.mock.calls.flat()).toStrictEqual([`${style}:2: state the reason of the suppression, see README.md\n`]);
    expect(process.exitCode).toBe(1);
  });
});
