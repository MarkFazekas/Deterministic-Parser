import { mkdirSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import { expect, it } from 'vitest';

import { makeFolder } from '../testing/make-folder.ts';
import { makePdf, write } from '../testing/make-pdf.ts';
import { noteFolder, readOriginals } from './originals.ts';
import { defaultLimits, readFolder } from './read-folder.ts';

/** A folder with two originals, and a way to take its inventory. */
function prepare(): { folder: string; state: string; take: (limits?: object) => Promise<void> } {
  const root = makeFolder();
  const [folder, state] = [path.join(root, 'in'), path.join(root, 'state')];
  mkdirSync(folder);
  mkdirSync(path.join(state, 'in'), { recursive: true });
  for (const name of ['one', 'two']) {
    writeFileSync(path.join(folder, `${name}.pdf`), makePdf({ pages: [write([10, 50, `Document ${name}`])] }));
  }
  const take = async (limits = {}): Promise<void> => {
    noteFolder(path.join(state, 'in'), folder);
    await readFolder(folder, path.join(state, 'in/documents.jsonl'), { ...defaultLimits, ...limits });
  };
  return { folder, state, take };
}

async function findGaps(state: string): Promise<readonly string[]> {
  const { gaps } = await readOriginals(state);
  return gaps;
}

it('has no gap after a complete inventory', async () => {
  const { folder, state, take } = prepare();
  await take();

  const { records, folders, gaps } = await readOriginals(state);

  expect(records).toHaveLength(2);
  expect(folders).toStrictEqual([folder]);
  expect(gaps).toStrictEqual([]);
});

it.each([
  {
    name: 'a new file',
    change: (folder: string) => {
      writeFileSync(path.join(folder, 'three.pdf'), 'x');
    },
    gap: 'three.pdf: new, changed or not read',
  },
  {
    name: 'a changed file',
    change: (folder: string) => {
      writeFileSync(path.join(folder, 'one.pdf'), 'x');
    },
    gap: 'one.pdf: new, changed or not read',
  },
  {
    name: 'a missing file',
    change: (folder: string) => {
      rmSync(path.join(folder, 'two.pdf'));
    },
    gap: 'two.pdf: missing',
  },
])('reports $name', async ({ change, gap }) => {
  const { folder, state, take } = prepare();
  await take();
  change(folder);

  expect(await findGaps(state)).toStrictEqual([`${folder}/${gap}`]);
});

it('reports an inventory that was stopped, a file that could not be read and a missing folder', async () => {
  const { folder, state, take } = prepare();
  await take({ runMilliseconds: 0 });

  expect(await findGaps(state)).toHaveLength(2);

  await take({ fileMilliseconds: 0 });

  expect(await findGaps(state)).toHaveLength(2);

  renameSync(folder, `${folder}-moved`);

  expect(await findGaps(state)).toStrictEqual([`${folder}: the folder is not there`]);
});

it('reports a state that does not say where the originals are', async () => {
  const { state } = prepare();
  writeFileSync(path.join(state, 'in/documents.jsonl'), '');

  expect(await findGaps(state)).toStrictEqual(['in: the folder is not there']);
});

it('refuses another folder with the same name', async () => {
  const { state, take } = prepare();
  await take();

  expect(() => {
    noteFolder(path.join(state, 'in'), state);
  }).toThrow('Another folder with this name');
});
