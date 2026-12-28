import { spawn } from 'node:child_process';
import { globSync, readFileSync } from 'node:fs';
import path from 'node:path';

import { hashBytes } from '../pdf/fingerprint.ts';

/** The parts of a result of the parser that the dev loop sorts by. The saved file has everything. */
export interface ParserAnswer {
  readonly status: string;
  readonly schema_version: { readonly document_type: string; readonly name: string; readonly version: string } | null;
  readonly leftovers?: readonly unknown[];
}

/** The words of a command to which the path of a PDF is added. */
export type ParserCommand = readonly [program: string, ...args: string[]];

/** The command line of the parser in a workspace. */
export function shippedParser(workspace: string): ParserCommand {
  return ['uv', 'run', '--project', workspace, 'deterministic-parser', 'parse'];
}

/** Changes with every file of the parser, so that a changed schema reads every document again. */
export function hashParser(workspace: string): string {
  const files = globSync('libs/parser/src/**/*.{py,json}', { cwd: workspace }).toSorted((left, right) =>
    left.localeCompare(right),
  );
  const hashes = files.map((file) => `${file} ${hashBytes(readFileSync(path.join(workspace, file)))}`);
  return hashBytes(Buffer.from(hashes.join('\n')));
}

/** Returns the JSON that the parser prints. Fails if it prints none, because then the parser itself does not work. */
export async function runParser([program, ...args]: ParserCommand, file: string): Promise<string> {
  return new Promise((resolve, reject) => {
    const child = spawn(program, [...args, file], { stdio: ['ignore', 'pipe', 'pipe'] });
    const [output, errors]: [Buffer[], Buffer[]] = [[], []];
    child.stdout.on('data', (part: Buffer) => {
      output.push(part);
    });
    child.stderr.on('data', (part: Buffer) => {
      errors.push(part);
    });
    child.on('error', reject);
    child.on('close', (code) => {
      const text = Buffer.concat(output).toString('utf8');
      if (text.startsWith('{')) {
        resolve(text);
      } else {
        reject(new Error(`The parser gave no result, exit code ${String(code)}: ${Buffer.concat(errors).toString()}`));
      }
    });
  });
}
