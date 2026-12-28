import { readFileSync } from 'node:fs';

import { findShortfalls } from './python-coverage.ts';

const shortfalls = process.argv.slice(2).flatMap((file) => findShortfalls(readFileSync(file, 'utf8')));

for (const shortfall of shortfalls) {
  process.stderr.write(`${shortfall}\n`);
  process.exitCode = 1;
}
