import { findHungarian } from './hungarian.ts';

const places = findHungarian(process.argv.slice(2));

for (const place of places) {
  process.stderr.write(`${place}: Hungarian text may stand only in .po files, see docs/human/engineering.md\n`);
  process.exitCode = 1;
}
