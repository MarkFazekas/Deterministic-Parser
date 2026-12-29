// cspell:ignore FFFD -- the number of a character

import { execFileSync } from 'node:child_process';

/** Runs Git in a folder and returns its output. Its messages go to the terminal. */
export function runGit(folder: string, ...args: readonly string[]): Buffer {
  // eslint-disable-next-line sonarjs/no-os-command-from-path -- a developer's own Git, wherever it is installed
  return execFileSync('git', args, { cwd: folder, maxBuffer: 1024 ** 3, stdio: ['ignore', 'pipe', 'inherit'] });
}

/**
 * Reads files, each given with the identifier of its content, by their names. It takes one process for all, because
 * starting Git takes long.
 */
export function readBlobs(
  folder: string,
  blobs: readonly (readonly [file: string, id: string])[],
): Map<string, Buffer> {
  // eslint-disable-next-line sonarjs/no-os-command-from-path -- a developer's own Git, wherever it is installed
  const output = execFileSync('git', ['cat-file', '--batch'], {
    cwd: folder,
    input: blobs.map(([, id]) => `${id}\n`).join(''),
    maxBuffer: 1024 ** 3,
    stdio: ['pipe', 'pipe', 'inherit'],
  });
  let start = 0;
  return new Map(
    blobs.map(([file, id]) => {
      // Such as `1a2b3c blob 12`, a line break, 12 bytes, and a line break.
      const end = output.indexOf('\n', start);
      const header = output.toString('utf8', start, end);
      const [, size] = /^[\da-f]+ blob (\d+)$/.exec(header) ?? [];
      if (size === undefined || !header.startsWith(id)) {
        throw new Error(`Git cannot read ${file}: ${header}`);
      }
      const bytes = output.subarray(end + 1, end + 1 + Number(size));
      if (bytes.length !== Number(size)) {
        throw new Error(`Git sent only ${String(bytes.length)} of the ${size} bytes of ${file}`);
      }
      start = end + bytes.length + 2;
      return [file, bytes];
    }),
  );
}

/** What decoding puts in place of bytes that are not valid UTF-8. */
const replacementCharacter = '\u{FFFD}';

/**
 * Splits the output of a Git command with the option `-z`. Fails at a name that is not valid UTF-8, because two such
 * names can look the same, and then one of the files would not be checked.
 */
export function splitEntries(output: Buffer): string[] {
  const entries = output
    .toString('utf8')
    .split('\0')
    .filter((entry) => entry !== '');
  const broken = entries.find((entry) => entry.includes(replacementCharacter));
  if (broken !== undefined) {
    throw new Error(`The name of a file is not valid UTF-8. Rename it, also in the commits before: ${broken}`);
  }
  return entries;
}
