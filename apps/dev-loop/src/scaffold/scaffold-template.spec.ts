import { cpSync, readFileSync } from 'node:fs';
import path from 'node:path';

import { check, resolveConfig } from 'prettier';
import { expect, it } from 'vitest';

import { makeFolder } from '../testing/make-folder.ts';
import { scaffoldTemplate } from './scaffold-template.ts';

const repository = path.join(import.meta.dirname, '../../../..');
const changedFiles = [
  'tsconfig.base.json',
  'libs/generator/core/src/lib/templates.ts',
  'libs/generator/core/src/lib/registry.spec.ts',
];

function prepare(): { workspace: string; read: (file: string) => string } {
  const workspace = makeFolder();
  for (const file of ['.prettierrc', ...changedFiles]) {
    cpSync(path.join(repository, file), path.join(workspace, file));
  }
  return { workspace, read: (file) => readFileSync(path.join(workspace, file), 'utf8') };
}

it('writes a formatted model and a sample', async () => {
  const { workspace, read } = prepare();
  const folder = 'libs/generator/templates/invoice/acme-web/0002';

  const files = await scaffoldTemplate(workspace, 'invoice/acme-web/0002');

  expect(files).toHaveLength(16);
  expect(read(`${folder}/model/src/index.ts`)).toBe("export { acmeWeb0002 } from './lib/template';\n");
  expect(JSON.parse(read(`${folder}/model/project.json`))).toMatchObject({
    name: 'invoice-acme-web-0002-model',
    tags: ['type:model', 'template:invoice/acme-web/0002'],
  });

  const unformatted: string[] = [];
  for (const file of files) {
    const options = await resolveConfig(path.join(workspace, file));
    if (!file.endsWith('.liquid') && !(await check(read(file), { ...options, filepath: file }))) {
      unformatted.push(file);
    }
  }

  expect(unformatted).toStrictEqual([]);
});

it.each(['invoice/acme-web/0002', 'zzz/last/0001'])('registers %s and changes nothing else', async (id) => {
  const { workspace, read } = prepare();
  const before = read('tsconfig.base.json').split('\n');

  await scaffoldTemplate(workspace, id);

  const [paths = '', list, listTest] = changedFiles.map((file) => read(file));

  expect(JSON.parse(paths)).toHaveProperty(['compilerOptions', 'paths', `@generator/${id.replaceAll('/', '-')}-model`]);
  expect(before.filter((line) => !paths.includes(line.replace(/,$/, '')))).toStrictEqual([]);
  expect(list).toMatch(/import \{ (?:acmeWeb0002|last0001) \} from/);
  expect(listTest).toContain(`version: '${id.slice(-4)}' },`);
});

it('refuses a wrong name and an existing template', async () => {
  const { workspace } = prepare();
  await scaffoldTemplate(workspace, 'invoice/acme-web/0002');

  await expect(scaffoldTemplate(workspace, 'Invoice/x')).rejects.toThrow('Not the name of a template version');
  await expect(scaffoldTemplate(workspace, 'invoice/acme-web/0002')).rejects.toThrow('exists already');
});
