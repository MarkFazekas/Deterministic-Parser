import { runGit, splitEntries } from '../run-git.ts';
import { templateFolderOf } from '../template-folder.ts';
import { type AllowList, isAllowList } from './allow-list.ts';
import type { PushedFile } from './check-privacy.ts';

/** Everything that a branch adds to what is public already. */
export interface Push {
  /**
   * The name of the branch, and each version of each file in the new commits, because a later commit does not remove an
   * earlier one.
   */
  readonly files: readonly PushedFile[];
  /** Names and lines of the text files where the branch started. */
  readonly publicTexts: readonly string[];
  readonly allowLists: readonly PushedList[];
  /** Folders of template versions that are not public yet. */
  readonly newTemplates: readonly string[];
}

/** A list with those of its lines that are not public yet. */
export interface PushedList extends AllowList {
  readonly added: readonly string[];
}

const binaryFile = /\.(?:pdf|woff2|png|jpe?g)$/i;

/** Reads the new commits of a branch, with their messages, and the files that are public already. */
export function readPush(repository: string, base: string): Push {
  const commits = runGit(repository, 'rev-list', 'HEAD', `^${base}`).toString('utf8').split('\n').filter(Boolean);
  const start = runGit(repository, 'merge-base', base, 'HEAD').toString('utf8').trim();
  const branch = runGit(repository, 'rev-parse', '--abbrev-ref', 'HEAD');
  const publicFiles = listBlobs(repository, start);
  const publicTemplates = new Set(Array.from(publicFiles.keys(), (file) => templateFolderOf(file)));
  const files = commits.flatMap((commit) => readCommit(repository, commit, new Set(publicFiles.values())));
  return {
    files: [
      { file: 'name of the branch', bytes: branch },
      ...files.map(({ file, bytes }) =>
        publicFiles.has(file) ? { file, bytes, before: readFile(repository, start, file) } : { file, bytes },
      ),
    ],
    newTemplates: [
      ...new Set(files.map(({ file }) => templateFolderOf(file)).filter((folder) => folder !== undefined)).difference(
        publicTemplates,
      ),
    ],
    publicTexts: readPublicTexts(repository, start),
    allowLists: readAllowLists(repository, start),
  };
}

/**
 * The message and the new or changed files of a commit, without those that are public already. A merge is compared with
 * the branch before it.
 */
function readCommit(repository: string, commit: string, publicBlobs: ReadonlySet<string>): PushedFile[] {
  const options = ['-r', '-z', '--root', '--no-commit-id', '--name-only', '--no-renames', '--diff-filter=AMT'];
  const changes = runGit(repository, 'diff-tree', ...options, '--diff-merges=first-parent', commit);
  const blobs = listBlobs(repository, commit);
  const files = splitEntries(changes).filter((file) => !publicBlobs.has(String(blobs.get(file))));
  return [
    { file: `message of ${commit.slice(0, 8)}`, bytes: runGit(repository, 'log', '-1', '--format=%B', commit) },
    ...files.map((file) => ({ file, bytes: readFile(repository, commit, file) })),
  ];
}

/** Reads the committed lists, because a line that is only on this machine would hide something unseen. */
function readAllowLists(repository: string, start: string): PushedList[] {
  const known = new Set(listFiles(repository, start));
  const lists = listFiles(repository, 'HEAD').filter((file) => isAllowList(file));
  return lists.map((file) => {
    const lines = readLines(repository, 'HEAD', file);
    const before = known.has(file) ? readLines(repository, start, file) : [];
    return { file, lines, added: [...new Set(lines).difference(new Set(before))] };
  });
}

function readLines(repository: string, commit: string, file: string): string[] {
  const text = readFile(repository, commit, file).toString('utf8');
  return text.split('\n').filter((line) => line !== '' && !line.startsWith('#'));
}

function listFiles(repository: string, commit: string): string[] {
  return splitEntries(runGit(repository, 'ls-tree', '-r', '-z', '--name-only', commit));
}

function readPublicTexts(repository: string, commit: string): string[] {
  const files = listFiles(repository, commit);
  const texts = files
    .filter((file) => !binaryFile.test(file))
    .map((file) => readFile(repository, commit, file).toString('utf8'));
  return [...files, ...texts.flatMap((text) => text.split('\n'))];
}

/** The files of a commit with the mode and the identifier of their content. */
function listBlobs(repository: string, commit: string): Map<string, string> {
  const entries = splitEntries(runGit(repository, 'ls-tree', '-r', '-z', commit));
  // Such as `100644 blob 1a2b3c`, a tab, and the path.
  return new Map(entries.map((entry) => [entry.slice(entry.indexOf('\t') + 1), entry.slice(0, entry.indexOf('\t'))]));
}

function readFile(repository: string, commit: string, file: string): Buffer {
  return runGit(repository, 'cat-file', 'blob', `${commit}:${file}`);
}
