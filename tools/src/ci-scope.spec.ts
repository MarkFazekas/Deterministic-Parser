import { describe, expect, it } from 'vitest';

import { decideScope, divideProjects, findUnownedFiles, readScope, type Run } from './ci-scope.ts';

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
      skip: ['typescript', 'python', 'python-coverage', 'cli-e2e', 'ui-e2e', 'parser-ui-e2e'],
    });
  });

  it('gives a change of the generator to its own jobs only', () => {
    const affected = ['generator-core', 'generator-cli-e2e', 'generator-ui-e2e', 'site'];

    expect(decideScope(affected, ['parser'])).toStrictEqual({
      typescript: ['generator-core', 'generator-cli-e2e', 'generator-ui-e2e'],
      python: [],
      skip: ['python', 'python-coverage', 'parser-ui-e2e'],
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

/** The projects of some templates, and one more. */
function nameProjects(templates: number): string[] {
  const names = Array.from({ length: templates }, (_, index) => `shop-${String(index)}`);
  return [...names.flatMap((name) => [`${name}-model`, `${name}-page`]), 'tools'];
}

describe('divideProjects', () => {
  it.each([
    [0, 1],
    [9, 1],
    [10, 2],
    [36, 4],
    [45, 5],
    [72, 8],
  ])('puts every project of %i templates in exactly one of %i parts', (templates, count) => {
    const projects = nameProjects(templates);
    const parts = divideProjects(projects);

    expect(parts.map(({ part }) => part)).toStrictEqual(
      Array.from({ length: count }, (_, index) => `${String(index + 1)}/${String(count)}`),
    );

    const dividedProjects = parts.flatMap((part) => part.projects.split(','));

    expect(dividedProjects).toHaveLength(projects.length);
    expect(new Set(dividedProjects)).toStrictEqual(new Set(projects));
  });

  it('gives every part its share of the pages', () => {
    const pages = divideProjects(nameProjects(45)).map(({ projects }) => projects.match(/-page/g)?.length);

    expect(pages).toStrictEqual([9, 9, 9, 9, 9]);
  });

  it('keeps one empty part when there is no project', () => {
    expect(divideProjects([])).toStrictEqual([{ part: '1/1', projects: '' }]);
  });
});

const register = 'libs/generator/core/src/lib/templates.ts';
const templateFile = 'libs/generator/templates/invoice/shop/0001/model/src/index.ts';
const otherTemplateFile = 'libs/generator/templates/invoice/other/0001/model/src/index.ts';

/** Stands in for git and Nx. `a` is affected, `known.lock` is an input of `parser`, and `core` of the CLI tests. */
function answer(...changedFiles: string[]): Run {
  const outputs: [string, string][] = [
    ['--name-only', changedFiles.map((file) => `${file}\0`).join('')],
    ['--unified=0', '--- a/list.ts\n+++ b/list.ts\n@@ -1 +1 @@\n-  shop0001,\n+  shop0002,\n'],
    ['ls-files', [templateFile, otherTemplateFile].join('\0')],
    ['--projects', '["parser"]'],
    ['known.lock', '["parser"]'],
    ['libs/core/index.ts', '["generator-cli-e2e"]'],
    ['--files', '[]'],
    ['--affected', '["a"]'],
  ];
  return (_, options) => outputs.find(([option]) => options.includes(option))?.[1] ?? '["a","b","parser"]';
}

describe('readScope', () => {
  it('takes the affected projects when every changed file is known', () => {
    const scope = readScope('base', ['libs/a'], answer('libs/a/index.ts', 'known.lock'));

    expect(scope).toMatchObject({
      typescript: ['a'],
      typescriptParts: [{ part: '1/1', projects: 'a' }],
      python: [],
    });
  });

  it.each([
    ['a file is unknown', 'base'],
    ['there is nothing to compare with', ''],
  ])('takes every project and test when %s', (_, base) => {
    const scope = readScope(base, ['libs/a'], answer('libs/a/index.ts', 'new.config.ts'));

    expect(scope).toMatchObject({ typescript: ['a', 'b'], python: ['parser'], skippedTests: '' });
  });

  it('leaves out the tests of the other templates when only one changed, also in the register', () => {
    const { skippedTests } = readScope('base', ['libs'], answer(templateFile, register, 'README.md'));

    expect('samples.spec.ts invoice/other/0001/samples/standard').toMatch(new RegExp(skippedTests));
    expect('samples.spec.ts invoice/shop/0001/samples/standard').not.toMatch(new RegExp(skippedTests));
  });

  it('leaves out no test when the tests depend on another changed file', () => {
    const { skippedTests } = readScope('base', ['libs'], answer(templateFile, 'libs/core/index.ts'));

    expect(skippedTests).toBe('');
  });

  describe('testParts', () => {
    const versions = Array.from({ length: 15 }, (_, index) => `invoice/shop-${String(index)}/0001`);
    const files = versions.map((version) => `libs/generator/templates/${version}/model/src/index.ts`);

    /** The parts for a change in a library of 15 template versions. */
    function readParts(base: string, changedFiles: readonly string[]): readonly string[] {
      const answerOther = answer(...changedFiles);
      return readScope(base, ['libs'], (program, options) =>
        options.includes('ls-files') ? files.join('\0') : answerOther(program, options),
      ).testParts;
    }

    it('starts a part for every seven template versions', () => {
      expect(readParts('', [])).toStrictEqual(['1/3', '2/3', '3/3']);
    });

    it('counts only the versions whose tests run', () => {
      expect(readParts('base', files.slice(0, 1))).toStrictEqual(['1/1']);
      expect(readParts('base', files.slice(0, 8))).toStrictEqual(['1/2', '2/2']);
    });

    it('keeps one part for the shared tests when no template is tested', () => {
      expect(readParts('base', ['README.md'])).toStrictEqual(['1/1']);
    });
  });
});
