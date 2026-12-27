import { runGit, splitEntries } from '../run-git.ts';
import type { PushedFile } from './check-privacy.ts';

/** Everything that a branch adds to what is public already. */
export interface Push {
  /** Each version of each file in the new commits, because a later commit does not remove an earlier one. */
  readonly files: readonly PushedFile[];
  /** Names and lines of the text files where the branch started. */
  readonly publicTexts: readonly string[];
}

const binaryFile = /\.(?:pdf|woff2|png|jpe?g)$/i;

/** Reads the new commits of a branch, with their messages, and the files that are public already. */
export function readPush(repository: string, base: string): Push {
  const commits = runGit(repository, 'rev-list', 'HEAD', `^${base}`).toString('utf8').split('\n').filter(Boolean);
  const start = runGit(repository, 'merge-base', base, 'HEAD').toString('utf8').trim();
  return {
    files: commits.flatMap((commit) => readCommit(repository, commit)),
    publicTexts: readPublicTexts(repository, start),
  };
}

/** The message and the new or changed files of a commit. A merge is compared with the branch before it. */
function readCommit(repository: string, commit: string): PushedFile[] {
  const options = ['-r', '-z', '--root', '--no-commit-id', '--name-only', '--no-renames', '--diff-filter=AMT'];
  const changes = runGit(repository, 'diff-tree', ...options, '--diff-merges=first-parent', commit);
  return [
    { file: `message of ${commit.slice(0, 8)}`, bytes: runGit(repository, 'log', '-1', '--format=%B', commit) },
    ...splitEntries(changes).map((file) => ({ file, bytes: readFile(repository, commit, file) })),
  ];
}

function readPublicTexts(repository: string, commit: string): string[] {
  const files = splitEntries(runGit(repository, 'ls-tree', '-r', '-z', '--name-only', commit));
  const texts = files
    .filter((file) => !binaryFile.test(file))
    .map((file) => readFile(repository, commit, file).toString('utf8'));
  return [...files, ...texts.flatMap((text) => text.split('\n'))];
}

function readFile(repository: string, commit: string, file: string): Buffer {
  return runGit(repository, 'cat-file', 'blob', `${commit}:${file}`);
}
