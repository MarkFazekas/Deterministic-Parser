import { spawn } from 'node:child_process';
import { globSync, readFileSync } from 'node:fs';
import path from 'node:path';

import { hashBytes } from '../pdf/fingerprint.ts';

/** The parts of a result of the parser that the dev loop sorts by. The saved file has everything. */
export interface ParserAnswer {
  readonly status: string;
  readonly schema_version: { readonly document_type: string; readonly name: string; readonly version: string } | null;
  readonly leftovers?: readonly unknown[];
  /** Why a file is unreadable. */
  readonly reason?: string;
  /** The error that stopped the schema. Its message can hold a text of the document. */
  readonly failure?: string | null;
}

/** The exit codes with which the parser prints a result. */
const answered: ReadonlySet<number | null> = new Set([0, 3, 4, 5, 6, 7]);

/** The words of a command to which the path of a PDF is added. */
export type ParserCommand = readonly [program: string, ...args: string[]];

/** The command line of the parser in a workspace. */
export function shippedParser(workspace: string): ParserCommand {
  return ['uv', 'run', '--project', workspace, 'deterministic-parser', 'parse'];
}

/** Changes with every file of the parser and with its packages, so that a changed schema reads every document again. */
export function hashParser(workspace: string): string {
  const files = globSync(['libs/parser/src/**/*.{py,json}', 'uv.lock'], { cwd: workspace }).toSorted((left, right) =>
    left.localeCompare(right),
  );
  const hashes = files.map((file) => `${file} ${hashBytes(readFileSync(path.join(workspace, file)))}`);
  return hashBytes(Buffer.from(hashes.join('\n')));
}

/**
 * Returns the JSON that the parser prints. Fails if it prints none, because then the parser itself does not work. The
 * error has none of its messages, which can hold a path or a text of the document.
 */
export async function runParser([program, ...args]: ParserCommand, file: string): Promise<string> {
  return new Promise((resolve, reject) => {
    const child = spawn(program, [...args, file], { stdio: ['ignore', 'pipe', 'ignore'] });
    const output: Buffer[] = [];
    child.stdout.on('data', (part: Buffer) => {
      output.push(part);
    });
    child.on('error', ({ code }: NodeJS.ErrnoException) => {
      reject(new Error(String(code)));
    });
    child.on('close', (code) => {
      if (answered.has(code)) {
        resolve(Buffer.concat(output).toString('utf8'));
      } else {
        reject(new Error(`exit code ${String(code)}`));
      }
    });
  });
}
