import { describe, expect, it } from 'vitest';

import { decideScope, findUnownedFiles, readScope, type Run } from './ci-scope.ts';

describe('findUnownedFiles', () => {
  it('leaves out the files of projects and those that only the repository checks read', () => {
    const files = ['libs/a/src/index.ts', 'docs/human/product.md', 'README.md', 'cspell.json', '.gitignore', 'LICENSE'];

    expect(findUnownedFiles(files, ['libs/a'])).toStrictEqual([]);
  });

  it('finds an unknown file, also next to a project with a similar name', () => {
    const files = ['new.config.ts', 'libs/ab/index.ts', '.github/workflows/ci.yml', 'libs/samples/output.pdf'];

    expect(findUnownedFiles(files, ['libs/a'])).toStrictEqual(files);
  });
});

describe('decideScope', () => {
  it('skips every scoped job when no project is affected', () => {
    expect(decideScope([], ['parser'])).toStrictEqual({
      typescript: [],
      python: [],
      skip: ['typescript', 'python', 'cli-e2e', 'ui-e2e', 'parser-ui-e2e'],
    });
  });

  it('gives a change of the generator to its own jobs only', () => {
    const affected = ['generator-core', 'generator-cli-e2e', 'generator-ui-e2e', 'site'];

    expect(decideScope(affected, ['parser'])).toStrictEqual({
      typescript: ['generator-core', 'generator-cli-e2e', 'generator-ui-e2e'],
      python: [],
      skip: ['python', 'parser-ui-e2e'],
    });
  });

  it('gives a change of the parser to its own jobs only', () => {
    expect(decideScope(['parser', 'parser-ui', 'parser-ui-e2e', 'site'], ['parser'])).toStrictEqual({
      typescript: ['parser-ui', 'parser-ui-e2e'],
      python: ['parser'],
      skip: ['cli-e2e', 'ui-e2e'],
    });
  });
});

/** Stands in for git and Nx: `a` is changed, `known.lock` is an input of `parser`, and there are three projects. */
function answer(...changedFiles: string[]): Run {
  return (program, options) => {
    if (program === 'git') {
      return changedFiles.map((file) => `${file}\0`).join('');
    }
    if (options.includes('--files')) {
      return options.includes('known.lock') ? '["parser"]' : '[]';
    }
    if (options.includes('--projects')) {
      return '["parser"]';
    }
    return options.includes('--affected') ? '["a"]' : '["a","b","parser"]';
  };
}

describe('readScope', () => {
  it('takes the affected projects when every changed file is known', () => {
    const { typescript, python } = readScope('base', ['libs/a'], answer('libs/a/index.ts', 'known.lock'));

    expect({ typescript, python }).toStrictEqual({ typescript: ['a'], python: [] });
  });

  it.each([
    ['a file is unknown', 'base'],
    ['there is nothing to compare with', ''],
  ])('takes every project when %s', (_, base) => {
    const { typescript, python } = readScope(base, ['libs/a'], answer('libs/a/index.ts', 'new.config.ts'));

    expect({ typescript, python }).toStrictEqual({ typescript: ['a', 'b'], python: ['parser'] });
  });
});
