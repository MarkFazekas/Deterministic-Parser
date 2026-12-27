import { findUnexplained } from './suppressions.ts';

// ESLint checks these with `workspace/require-suppression-reason`, which can tell a comment from a string.
const files = process.argv.slice(2).filter((file) => !/\.(?:ts|mts|mjs)$/.test(file));

for (const place of findUnexplained(files)) {
  process.stderr.write(`${place}: state the reason of the suppression, see README.md\n`);
  process.exitCode = 1;
}
