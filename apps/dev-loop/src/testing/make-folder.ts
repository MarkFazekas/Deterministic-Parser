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

/** Turns a folder into a repository that does not depend on the settings of the machine. */
export function initRepository(folder: string): void {
  runGit(folder, 'init', '-q', '-b', 'main');
  runGit(folder, 'config', 'user.name', 'Test');
  runGit(folder, 'config', 'user.email', 'test@example.com');
  runGit(folder, 'config', 'commit.gpgsign', 'false');
  runGit(folder, 'config', 'core.hooksPath', '/dev/null');
}

/** Commits everything in a repository. */
export function commitAll(repository: string, message: string): void {
  runGit(repository, 'add', '-A');
  runGit(repository, 'commit', '-q', '-m', message);
}
