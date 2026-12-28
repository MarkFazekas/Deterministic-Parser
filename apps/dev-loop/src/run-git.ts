import { execFileSync } from 'node:child_process';

/** Runs Git in a folder and returns its output. Its messages go to the terminal. */
export function runGit(folder: string, ...args: readonly string[]): Buffer {
  // eslint-disable-next-line sonarjs/no-os-command-from-path -- a developer's own Git, wherever it is installed
  return execFileSync('git', args, { cwd: folder, maxBuffer: 1024 ** 3, stdio: ['ignore', 'pipe', 'inherit'] });
}

/** Splits the output of a Git command with the option `-z`. */
export function splitEntries(output: Buffer): string[] {
  return output
    .toString('utf8')
    .split('\0')
    .filter((entry) => entry !== '');
}
