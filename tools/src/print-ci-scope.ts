import { execFileSync } from 'node:child_process';
import path from 'node:path';

import { readScope } from './ci-scope.ts';
import { readProjects } from './projects.ts';

// Prints the outputs of the job `scope`. Its argument is the commit to compare with; without one, everything runs.
const [base = ''] = process.argv.slice(2);
const roots = readProjects(path.join(import.meta.dirname, '../..')).map(({ root }) => root);
const { typescript, python, skip, skippedTests } = readScope(base, roots, (program, options) =>
  execFileSync(program, options, { encoding: 'utf8', maxBuffer: 1e8 }),
);

// Few projects or tests are done sooner in one part than a second runner needs to start.
const typescriptParts = typescript.length > 12 ? ['lint typecheck', 'test build'] : ['lint typecheck test build'];
const testParts = skippedTests === '' ? ['1/2', '2/2'] : ['1/1'];
const outputs = {
  typescript: typescript.join(','),
  'typescript-parts': JSON.stringify(typescriptParts),
  python: python.join(','),
  skip: JSON.stringify(skip),
  'test-parts': JSON.stringify(testParts),
  'skipped-tests': skippedTests,
};
for (const [name, value] of Object.entries(outputs)) {
  process.stdout.write(`${name}=${value}\n`);
}
