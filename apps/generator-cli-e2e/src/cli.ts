import { execFileSync } from 'node:child_process';
import path from 'node:path';

/** The program that `npm run build` makes. */
export const builtProgram = path.join(import.meta.dirname, '../../../dist/apps/generator-cli/main.mjs');

/** Runs the built CLI, returns its output, and fails with its messages when it does not exit with 0. */
export function runCli(args: readonly string[], environment = process.env, program = builtProgram): string {
  return execFileSync(process.execPath, [program, ...args], { encoding: 'utf8', env: environment, stdio: 'pipe' });
}
