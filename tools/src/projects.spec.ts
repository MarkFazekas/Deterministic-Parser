import path from 'node:path';

import { describe, expect, it } from 'vitest';

import { boundaryConstraints, filesOf, parseProject, type Project, readProjects } from './projects.ts';

const model: Project = { root: 'a', type: 'model', template: 'template:invoice/example/0001' };

describe('readProjects', () => {
  it('finds the projects of this workspace with their types', () => {
    const projects = readProjects(path.join(import.meta.dirname, '../..'));

    expect(projects).toContainEqual({ root: 'libs/generator/core', type: 'core' });
    expect(projects).toContainEqual({ root: 'tools', type: 'tool' });
  });
});

describe('parseProject', () => {
  it('accepts a template tag before or after the type', () => {
    expect(parseProject('a', ['type:model', 'template:invoice/example/0001'])).toStrictEqual(model);
    expect(parseProject('a', ['template:invoice/example/0001', 'type:model'])).toStrictEqual(model);
  });

  it.each([[[]], [['core']], [['type:unknown']], [['type:core', 'type:cli']]])(
    'needs exactly one known type: %j',
    (tags) => {
      expect(() => parseProject('a', tags)).toThrow('a: needs exactly one tag type:<shared|model|');
    },
  );

  it.each([
    [['type:model']],
    [['type:page', 'template:example']],
    [['type:page', 'template:a/b/0001', 'template:a/b/0002']],
    [['type:core', 'template:a/b/0001']],
    [['type:core', 'other']],
  ])('needs a template tag exactly where it belongs: %j', (tags) => {
    expect(() => parseProject('a', tags)).toThrow('a: a model or page needs one tag like');
  });
});

describe('boundaryConstraints', () => {
  it('keeps a template version to itself and the shared code', () => {
    const page: Project = { ...model, root: 'b', type: 'page' };

    expect(
      boundaryConstraints([model, page]).filter(({ sourceTag }) => sourceTag.startsWith('template:')),
    ).toStrictEqual([
      {
        sourceTag: 'template:invoice/example/0001',
        onlyDependOnLibsWithTags: [
          'template:invoice/example/0001',
          'template:invoice/example',
          'type:shared',
          'type:form',
        ],
      },
    ]);
  });

  it('keeps what the versions of a template share away from each version', () => {
    const common: Project = { root: 'c', type: 'model', template: 'template:invoice/example' };

    expect(boundaryConstraints([common])).toContainEqual({
      sourceTag: 'template:invoice/example',
      onlyDependOnLibsWithTags: ['template:invoice/example', 'type:shared', 'type:form'],
    });
  });

  it('keeps Angular and RxJS out of everything the CLI uses', () => {
    const banned = boundaryConstraints([]).filter(({ bannedExternalImports }) => bannedExternalImports !== undefined);

    expect(banned.map(({ sourceTag }) => sourceTag)).toStrictEqual([
      'type:shared',
      'type:model',
      'type:core',
      'type:renderer',
      'type:cli',
    ]);
  });
});

describe('boundaryConstraints of the parser', () => {
  it('keep the code of the generator out of its page and tests', () => {
    const parser = boundaryConstraints([]).filter(({ sourceTag }) => sourceTag.startsWith('type:parser-'));

    expect(parser).toStrictEqual([
      { sourceTag: 'type:parser-app', onlyDependOnLibsWithTags: [] },
      { sourceTag: 'type:parser-e2e', onlyDependOnLibsWithTags: [] },
    ]);
  });
});

describe('filesOf', () => {
  it('returns one pattern per project of the given types', () => {
    expect(filesOf([model, { root: 'b', type: 'core' }], ['model'], 'css')).toStrictEqual(['a/**/*.css']);
  });
});
