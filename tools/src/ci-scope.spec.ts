import { describe, expect, it } from 'vitest';

import { decideScope, findUnownedFiles } from './ci-scope.ts';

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
