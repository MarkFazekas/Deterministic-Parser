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
      start = end + bytes.length + 2;
      return [file, bytes];
    }),
  );
}

/** Splits the output of a Git command with the option `-z`. */
export function splitEntries(output: Buffer): string[] {
  return output
    .toString('utf8')
    .split('\0')
    .filter((entry) => entry !== '');
}
