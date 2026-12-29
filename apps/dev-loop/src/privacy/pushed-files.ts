import { readBlobs, runGit, splitEntries } from '../run-git.ts';
import { learnSchemas, listSchemasAlone } from '../schema-files.ts';
import { listTemplates } from '../template-folder.ts';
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
  /** The template versions that the new commits touch, such as `invoice/acme/0001`. */
  readonly templates: readonly string[];
  /** The touched schema versions without a template of the same name. */
  readonly schemas: readonly string[];
}

/** A list with those of its lines that are not public yet. */
export interface PushedList extends AllowList {
  readonly added: readonly string[];
}

const binaryFile = /\.(?:pdf|woff2|png|jpe?g)$/i;

/** Reads the new commits of a branch, with their messages, and the files that are public already. */
export function readPush(repository: string, base: string): Push {
  const commits = listWords(repository, 'rev-list', 'HEAD', `^${base}`);
  const start = runGit(repository, 'merge-base', base, 'HEAD').toString('utf8').trim();
  const branch = runGit(repository, 'rev-parse', '--abbrev-ref', 'HEAD');
  const publicBlobs = new Set(listWords(repository, 'rev-list', '--objects', '--no-object-names', base));
  const changes = commits.map((commit) => readCommit(repository, commit, publicBlobs));
  const paths = changes.flatMap((change) => change.paths);
  const allFiles = listFiles(repository, 'HEAD');
  const findSchemas = learnSchemas([...allFiles, ...paths], (file) =>
    allFiles.includes(file) ? readFile(repository, 'HEAD', file).toString('utf8') : '',
  );
  // The name of a schema finds the template also for test data whose own path has no name.
  const findTemplates = (files: readonly string[]): string[] =>
    listTemplates([...files, ...files.flatMap((file) => findSchemas(file))], allFiles);
  const findAlone = (files: readonly string[]): string[] =>
    listSchemasAlone(files, [...allFiles, ...paths], findSchemas);
  return {
    files: [
      { file: 'name of the branch', isLabel: true, bytes: branch },
      ...changes
        .flatMap(({ files }) => files)
        .map((file) => ({
          ...file,
          schemas: findSchemas(file.file),
          owners: [...findTemplates([file.file]), ...findAlone([file.file])],
        })),
    ],
    templates: findTemplates(paths),
    schemas: findAlone(paths),
    publicTexts: [...readPublicTexts(repository, start), ...readOlderTexts(repository, base, start)],
    allowLists: readAllowLists(repository, start),
  };
}

/** The paths that a commit adds or changes, and everything of it that has to be checked. */
interface Change {
  readonly paths: readonly string[];
  readonly files: readonly PushedFile[];
}

/**
 * Reads the message and the new or changed files of a commit. In a merge these are the files that differ from every
 * parent, such as one with a conflict that somebody resolved. Of a file whose content is or was public, only a new path
 * is checked.
 */
function readCommit(repository: string, commit: string, publicBlobs: ReadonlySet<string>): Change {
  const options = ['-r', '-z', '-c', '--root', '--no-commit-id', '--name-only', '--no-renames'];
  const blobs = listBlobs(repository, commit);
  const changed = splitEntries(runGit(repository, 'diff-tree', ...options, commit)).filter((file) => blobs.has(file));
  const parents = listWords(repository, 'rev-parse', `${commit}^@`).map((parent) => listBlobs(repository, parent));
  const { known = [], fresh = [] } = Object.groupBy(changed, (file) =>
    publicBlobs.has(String(blobs.get(file))) ? 'known' : 'fresh',
  );
  const moved = known.filter((file) => parents.every((before) => !before.has(file)));
  const name = commit.slice(0, 8);
  const contents = readFiles(repository, blobs, fresh);
  const older = parents.map((before) => readFiles(repository, before, fresh));
  return {
    paths: [...fresh, ...moved],
    files: [
      { file: `message of ${name}`, isLabel: true, bytes: runGit(repository, 'log', '-1', '--format=%B', commit) },
      ...moved.map((file) => ({ file: `name of a file in ${name}`, isLabel: true, bytes: Buffer.from(file) })),
      ...Array.from(contents, ([file, bytes]) => ({
        file,
        bytes,
        before: older.flatMap((before) => before.get(file) ?? []),
      })),
    ],
  };
}

/**
 * The names and lines of older public states that the branch contains, because it started from one or merged one, as
 * far as they changed since.
 */
function readOlderTexts(repository: string, base: string, start: string): string[] {
  const edges = listWords(repository, 'rev-list', '--boundary', 'HEAD', `^${base}`)
    .filter((line) => line.startsWith('-'))
    .map((line) => line.slice(1));
  const known = new Set(listBlobs(repository, start).values());
  return edges.flatMap((commit) => {
    const changed = [...listBlobs(repository, commit)].filter(([, blob]) => !known.has(blob));
    return readTexts(
      repository,
      commit,
      changed.map(([file]) => file),
    );
  });
}

/** Reads the committed lists, because a line that is only on this machine would hide something unseen. */
function readAllowLists(repository: string, start: string): PushedList[] {
  const files = listFiles(repository, 'HEAD').filter((file) => isAllowList(file));
  const lists = readFiles(repository, listBlobs(repository, 'HEAD'), files);
  const older = readFiles(repository, listBlobs(repository, start), files);
  return Array.from(lists, ([file, bytes]) => {
    const lines = listLines(bytes);
    const before = listLines(older.get(file) ?? Buffer.alloc(0));
    return { file, lines, added: [...new Set(lines).difference(new Set(before))] };
  });
}

function listLines(bytes: Buffer): string[] {
  return bytes
    .toString('utf8')
    .split('\n')
    .filter((line) => line !== '' && !line.startsWith('#'));
}

function listFiles(repository: string, commit: string): string[] {
  return splitEntries(runGit(repository, 'ls-tree', '-r', '-z', '--name-only', commit));
}

function readPublicTexts(repository: string, commit: string): string[] {
  return readTexts(repository, commit, listFiles(repository, commit));
}

function readTexts(repository: string, commit: string, files: readonly string[]): string[] {
  const texts = readFiles(
    repository,
    listBlobs(repository, commit),
    files.filter((file) => !binaryFile.test(file)),
  );
  return [...files, ...texts.values().flatMap((bytes) => bytes.toString('utf8').split('\n'))];
}

/** The files of a commit with the identifier of their content. */
function listBlobs(repository: string, commit: string): Map<string, string> {
  const entries = splitEntries(runGit(repository, 'ls-tree', '-r', '-z', commit));
  // Such as `100644 blob 1a2b3c`, a tab, and the path.
  return new Map(
    entries.map((entry) => {
      const tab = entry.indexOf('\t');
      return [entry.slice(tab + 1), entry.slice(entry.lastIndexOf(' ', tab) + 1, tab)];
    }),
  );
}

/** Reads those of the files that a commit with these blobs has. */
function readFiles(
  repository: string,
  blobs: ReadonlyMap<string, string>,
  files: readonly string[],
): Map<string, Buffer> {
  return readBlobs(
    repository,
    files.flatMap((file) => {
      const id = blobs.get(file);
      return id === undefined ? [] : [[file, id]];
    }),
  );
}

/** The output of a Git command that prints one word on each line. */
function listWords(repository: string, ...args: readonly string[]): string[] {
  return runGit(repository, ...args)
    .toString('utf8')
    .split('\n')
    .filter((line) => line !== '');
}

function readFile(repository: string, commit: string, file: string): Buffer {
  return runGit(repository, 'cat-file', 'blob', `${commit}:${file}`);
}
