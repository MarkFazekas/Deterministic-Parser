import { describe, expect, it } from 'vitest';

import { forFiles, off } from './eslint-config.ts';

describe('forFiles', () => {
  it('limits each config to the files', () => {
    const rules = { eqeqeq: 'error' } as const;

    expect(forFiles(['a/*.ts'], [{ rules }, { files: ['b'], rules }])).toStrictEqual([
      { files: ['a/*.ts'], rules },
      { files: ['a/*.ts'], rules },
    ]);
  });

  it('returns nothing without files', () => {
    expect(forFiles([], [{ rules: {} }])).toStrictEqual([]);
  });
});

describe('off', () => {
  it('names the rules with the prefix of the plugin', () => {
    expect(off('unicorn', ['no-null'])).toStrictEqual({ 'unicorn/no-null': 'off' });
  });
});
