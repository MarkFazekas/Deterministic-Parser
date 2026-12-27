import { writeFileSync } from 'node:fs';
import path from 'node:path';

import { expect, it } from 'vitest';

import { findPrivateFolder } from '../private-folder.ts';
import { runGit } from '../run-git.ts';
import { commitAll, makeFolder } from '../testing/make-folder.ts';
import { readPush } from './pushed-files.ts';

/** A repository with a public commit on `main` and a branch `work`. */
function makeRepository(): { repository: string; commit: (message: string, file: string, text: string) => void } {
  const repository = makeFolder();
  const commit = (message: string, file: string, text: string): void => {
    writeFileSync(path.join(repository, file), text);
    commitAll(repository, message);
  };
  runGit(repository, 'init', '-q', '-b', 'main');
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
    'message: remove the mistake',
    'new é.txt: harmless',
    'message: add a mistake',
    'new é.txt: secret',
  ]);
  expect(readPush(repository, 'main').publicTexts).toStrictEqual(['old.pdf', 'public.txt', 'one', 'two']);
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

it('finds the private folder of the main clone from a worktree', () => {
  const { repository } = makeRepository();
  const worktree = path.join(repository, 'worktree');
  runGit(repository, 'worktree', 'add', '-q', '--detach', worktree);

  expect(findPrivateFolder(worktree)).toBe(findPrivateFolder(repository));
  expect(findPrivateFolder(repository)).toMatch(/dev-loop-[^/]+\/private$/);
});
