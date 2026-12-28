import path from 'node:path';

import { runGit } from './run-git.ts';

/**
 * The ignored folder `private` of the main clone, also when called in a worktree, where it would be lost with the
 * worktree.
 */
export function findPrivateFolder(workspace: string): string {
  const gitFolder = runGit(workspace, 'rev-parse', '--path-format=absolute', '--git-common-dir').toString('utf8');
  return path.join(path.dirname(gitFolder.trim()), 'private');
}
