import { execFileSync } from 'node:child_process';
import path from 'node:path';

import { decideScope, findUnownedFiles } from './ci-scope.ts';
import { readProjects } from './projects.ts';

// Prints the outputs of the job `scope`. Its argument is the commit to compare with; without one, everything runs.

const [base = ''] = process.argv.slice(2);

function run(program: string, options: readonly string[]): string {
  return execFileSync(program, options, { encoding: 'utf8', maxBuffer: 1e8 });
}

function showProjects(...options: string[]): string[] {
  return JSON.parse(run('npx', ['nx', 'show', 'projects', '--json', ...options])) as string[];
}

/** Without renames, so that the old place of a moved file counts too. */
function listChangedFiles(): string[] {
  return run('git', ['diff', '--name-only', '--no-renames', '-z', base, 'HEAD']).split('\0').filter(Boolean);
}

/** Whether the change has a file that neither Nx nor this script knows, so that nobody can say what it affects. */
function hasUnknownFile(): boolean {
  const roots = readProjects(path.join(import.meta.dirname, '../..')).map(({ root }) => root);
  return findUnownedFiles(listChangedFiles(), roots).some(
    (file) => showProjects('--affected', '--files', file).length === 0,
  );
}

const isEverything = base === '' || hasUnknownFile();
const affected = isEverything ? showProjects() : showProjects('--affected', '--base', base, '--head', 'HEAD');
const { typescript, python, skip } = decideScope(affected, showProjects('--projects', 'tag:type:python'));

process.stdout.write(`typescript=${typescript.join(',')}\npython=${python.join(',')}\nskip=${JSON.stringify(skip)}\n`);
