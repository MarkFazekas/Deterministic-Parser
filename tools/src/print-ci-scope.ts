import { execFileSync } from 'node:child_process';
import path from 'node:path';

import { readScope } from './ci-scope.ts';
import { readProjects } from './projects.ts';

// Prints the outputs of the job `scope`. Its argument is the commit to compare with; without one, everything runs.
const [base = ''] = process.argv.slice(2);
const roots = readProjects(path.join(import.meta.dirname, '../..')).map(({ root }) => root);
const { typescript, python, skip } = readScope(base, roots, (program, options) =>
  execFileSync(program, options, { encoding: 'utf8', maxBuffer: 1e8 }),
);

process.stdout.write(`typescript=${typescript.join(',')}\npython=${python.join(',')}\nskip=${JSON.stringify(skip)}\n`);
