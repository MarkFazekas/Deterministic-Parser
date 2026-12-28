import { appendFileSync, chmodSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import { expect, it } from 'vitest';

import { makeFolder } from '../testing/make-folder.ts';
import { makePdf, write } from '../testing/make-pdf.ts';
import { defaultLimits, readFolder, readRecords } from './read-folder.ts';

/** A folder with two documents, the place of the state, and a way to read them. */
function prepare(): { folder: string; state: string; read: (limits?: object) => Promise<[string[], number]> } {
  const root = makeFolder();
  const [folder, state] = [path.join(root, 'in'), path.join(root, 'state/documents.jsonl')];
  mkdirSync(path.join(folder, '2026'), { recursive: true });
  for (const name of ['b', '2026/a']) {
    writeFileSync(path.join(folder, `${name}.pdf`), makePdf({ pages: [write([10, 50, `Document ${name}`])] }));
  }
  const read = async (limits = {}): Promise<[string[], number]> => {
    const { records, remaining } = await readFolder(folder, state, { ...defaultLimits, ...limits });
    return [records.map(({ file }) => file), remaining];
  };
  return { folder, state, read };
}

it('reads every file, and none of them twice', async () => {
  const { state, read } = prepare();

  expect(await read()).toStrictEqual([['2026/a.pdf', 'b.pdf'], 0]);

  const saved = readFileSync(state, 'utf8');

  expect(await read()).toStrictEqual([['2026/a.pdf', 'b.pdf'], 0]);
  expect(readFileSync(state, 'utf8')).toBe(saved);
});

it('reads several files with one worker', async () => {
  const { folder, state } = prepare();

  const { records } = await readFolder(folder, state, { ...defaultLimits, workers: 1 });

  expect(records.map(({ texts }) => texts[0]?.text)).toStrictEqual(['Document 2026/a', 'Document b']);
});

it('continues after a run that was stopped by its time limit or in the middle of a line', async () => {
  const { state, read } = prepare();

  expect(await read({ runMilliseconds: 0 })).toStrictEqual([[], 2]);

  appendFileSync(state, '\n{ "file": "b.p');

  expect(await read()).toMatchObject([{}, 0]);
  expect(readRecords(state)).toHaveLength(2);
});

it('reads a file again that was replaced', async () => {
  const { folder, state, read } = prepare();
  await read();
  writeFileSync(path.join(folder, 'b.pdf'), makePdf({ pages: [write([10, 50, 'Another document'])] }));

  const { records } = await readFolder(folder, state);

  expect(records.map(({ texts }) => texts[0]?.text)).toStrictEqual(['Document 2026/a', 'Another document']);
});

it('gives up on a file that takes too long or cannot be opened, and goes on', async () => {
  const { folder, state } = prepare();
  chmodSync(path.join(folder, 'b.pdf'), 0);
  const { records } = await readFolder(folder, state);

  expect(records.map(({ setAside }) => setAside)).toStrictEqual([
    'no text, probably a scan',
    'cannot be read: too slow or crashed',
  ]);

  const slow = await readFolder(folder, `${state}.slow`, { ...defaultLimits, fileMilliseconds: 0, workers: 1 });

  expect(slow.records.map(({ pageCount }) => pageCount)).toStrictEqual([0, 0]);
});
