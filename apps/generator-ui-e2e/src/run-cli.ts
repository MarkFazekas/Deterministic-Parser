import { execFileSync } from 'node:child_process';
import path from 'node:path';

/** The program that `npm run build` makes. */
export const program = path.join(import.meta.dirname, '../../../dist/apps/generator-cli/main.mjs');

/** Runs the built CLI and returns its output. Fails when the command does. */
export function runCli(...command: readonly string[]): string {
  return execFileSync(process.execPath, [program, ...command], { encoding: 'utf8' });
}
