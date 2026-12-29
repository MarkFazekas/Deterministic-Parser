import { mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import { expect, it, vi } from 'vitest';

import { findPrivateFolder } from '../private-folder.ts';
import { readBlobs, runGit } from '../run-git.ts';
import { commitAll, initRepository, makeFolder } from '../testing/make-folder.ts';
import { readPush } from './pushed-files.ts';

/** A repository with a public commit on `main` and a branch `work`. */
function makeRepository(): { repository: string; commit: (message: string, file: string, text: string) => void } {
  const repository = makeFolder();
  const commit = (message: string, file: string, text: string): void => {
    writeFileSync(path.join(repository, file), text);
    commitAll(repository, message);
  };
  initRepository(repository);
  writeFileSync(path.join(repository, 'old.pdf'), 'binary');
  commit('start', 'public.txt', 'one\ntwo');
  runGit(repository, 'switch', '-q', '-c', 'work');
  return { repository, commit };
}

function readTexts(repository: string): string[] {
  const { files } = readPush(repository, 'main');
  return files.map(({ file, bytes }) => `${file.replace(/ of .*/, '')}: ${Buffer.from(bytes).toString('utf8').trim()}`);
}

it('reads every version of the new files, every message and the public texts', () => {
  const { repository, commit } = makeRepository();
  commit('add a mistake', 'new é.txt', 'secret');
  commit('remove the mistake', 'new é.txt', 'harmless');

  expect(readTexts(repository)).toStrictEqual([
    'name: work',
    'message: remove the mistake',
    'new é.txt: harmless',
    'message: add a mistake',
    'new é.txt: secret',
  ]);
  expect(readPush(repository, 'main').publicTexts).toStrictEqual(['old.pdf', 'public.txt', 'one', 'two']);
});

it('reads several files at once byte by byte, and fails when one is missing', () => {
  const { repository, commit } = makeRepository();
  const texts = ['', '\n', 'é\n\nblob 3\n', 'no line break'];
  const blobs = texts.map((text, index) => {
    commit(`add ${String(index)}`, 'a.txt', text);
    return [`${String(index)}.txt`, runGit(repository, 'rev-parse', 'HEAD:a.txt').toString('utf8').trim()] as const;
  });

  expect(readBlobs(repository, blobs).values().map(String).toArray()).toStrictEqual(texts);
  expect(() => readBlobs(repository, [...blobs, ['lost.txt', 'f'.repeat(40)]])).toThrow('Git cannot read lost.txt');
  expect(readBlobs(repository, [])).toStrictEqual(new Map());
});

it('fails when Git stops in the middle of a file', () => {
  const folder = makeFolder();
  const id = 'a'.repeat(40);
  writeFileSync(path.join(folder, 'git'), `#!/bin/sh\ncat >/dev/null\nprintf '${id} blob 9\\ncut'\n`, { mode: 0o755 });
  vi.stubEnv('PATH', `${folder}:${process.env['PATH'] ?? ''}`);

  expect(() => readBlobs(folder, [['last.txt', id]])).toThrow('Git sent only 3 of the 9 bytes of last.txt');

  vi.unstubAllEnvs();
});

it('reads files with unusual names, and the same content under two names', () => {
  const { repository, commit } = makeRepository();
  const names = ['"quoted" \'name\'.txt', 'Müller.txt', 'two\nlines.txt', 'a.pdf', 'b.pdf'];
  for (const name of names) {
    writeFileSync(path.join(repository, name), name.endsWith('.pdf') ? '%PDF-same' : name);
  }
  commit('add', 'last.txt', 'last');

  const { files } = readPush(repository, 'main');
  const texts = new Map(files.map(({ file, bytes }) => [file, Buffer.from(bytes).toString('utf8')]));

  expect(names.map((name) => texts.get(name))).toStrictEqual([...names.slice(0, 3), '%PDF-same', '%PDF-same']);
});

it('fails at names that are not valid UTF-8, because two of them can look the same', () => {
  const { repository, commit } = makeRepository();
  for (const letter of [0xe8, 0xe9]) {
    writeFileSync(Buffer.concat([Buffer.from(`${repository}/M`), Buffer.from([letter]), Buffer.from('.txt')]), 'x');
  }
  commit('add', 'last.txt', 'last');

  expect(() => readPush(repository, 'main')).toThrow('not valid UTF-8');
});

it('takes only committed lines of the allow lists, and tells the new ones', () => {
  const { repository, commit } = makeRepository();
  const file = 'apps/dev-loop/allowed.txt';
  const template = 'libs/generator/templates/invoice/acme/0001';
  mkdirSync(path.join(repository, 'apps/dev-loop'), { recursive: true });
  mkdirSync(path.join(repository, template, 'samples'), { recursive: true });

  expect(readPush(repository, 'main').allowLists).toStrictEqual([]);

  commit('allow', file, '# Comment\n\nInvoice Number\n');
  runGit(repository, 'branch', '-f', 'main', 'HEAD');
  commit('allow more', file, '# Comment\n\nInvoice Number\nAmount Due\n');
  commit('allow for a template', `${template}/allowed.txt`, 'Acme\n');
  commit('not a list', `${template}/samples/allowed.txt`, 'Other\n');
  commit('not a list either', 'allowed.txt', 'Other\n');
  writeFileSync(path.join(repository, file), 'not committed');

  expect(readPush(repository, 'main').allowLists).toStrictEqual([
    { file, lines: ['Invoice Number', 'Amount Due'], added: ['Amount Due'] },
    { file: `${template}/allowed.txt`, lines: ['Acme'], added: ['Acme'] },
  ]);
});

it('reads what a merge changed', () => {
  const { repository, commit } = makeRepository();
  commit('here', 'here.txt', 'here');
  runGit(repository, 'switch', '-q', '-c', 'side', 'main');
  commit('there', 'there.txt', 'there');
  runGit(repository, 'switch', '-q', 'work');
  runGit(repository, 'merge', '-q', '--no-commit', '--no-ff', 'side');
  commit('merge', 'public.txt', 'slipped in');

  expect(readTexts(repository)).toContain('public.txt: slipped in');
});

it('leaves out a file that a merge brings from the public branch', () => {
  const { repository, commit } = makeRepository();
  commit('here', 'here.txt', 'here');
  runGit(repository, 'switch', '-q', 'main');
  commit('public change', 'there.txt', 'there');
  runGit(repository, 'switch', '-q', 'work');
  runGit(repository, 'merge', '-q', '--no-edit', 'main');

  expect(readTexts(repository)).toStrictEqual([
    'name: work',
    expect.stringMatching(/^message: Merge/),
    'message: here',
    'here.txt: here',
  ]);
});

it('finds the private folder of the main clone from a worktree', () => {
  const { repository } = makeRepository();
  const worktree = path.join(repository, 'worktree');
  runGit(repository, 'worktree', 'add', '-q', '--detach', worktree);

  expect(findPrivateFolder(worktree)).toBe(findPrivateFolder(repository));
  expect(findPrivateFolder(repository)).toMatch(/dev-loop-[^/]+\/private$/);
});
