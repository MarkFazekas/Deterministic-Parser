// cspell:ignore gpgsign -- a setting of Git

import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

import { onTestFinished } from 'vitest';

import { runGit } from '../run-git.ts';

/** Makes an empty folder that is deleted after the test. */
export function makeFolder(): string {
  const folder = mkdtempSync(path.join(tmpdir(), 'dev-loop-'));
  onTestFinished(() => {
    rmSync(folder, { recursive: true });
  });
  return folder;
}

/** Commits everything in a repository, without the settings of the developer. */
export function commitAll(repository: string, message: string): void {
  const settings = [
    'user.name=Test',
    'user.email=test@example.com',
    'commit.gpgsign=false',
    'core.hooksPath=/dev/null',
  ];
  runGit(repository, 'add', '-A');
  runGit(repository, ...settings.flatMap((setting) => ['-c', setting]), 'commit', '-q', '-m', message);
}
