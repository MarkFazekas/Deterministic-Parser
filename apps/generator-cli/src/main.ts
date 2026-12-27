import { once } from 'node:events';
import { readFileSync } from 'node:fs';

import { listTemplates } from '@generator/core';
import { renderPdf } from '@generator/renderer';

import { runCli } from './cli';
import { writeWholeFile } from './write-whole-file';

process.exitCode = await runCli(process.argv.slice(2), {
  templates: listTemplates(),
  readFile: (file) => readFileSync(file),
  writeFile: writeWholeFile,
  renderPdf,
  untilStopped: () => Promise.race([once(process, 'SIGINT'), once(process, 'SIGTERM')]),
  writeOutput: (text) => process.stdout.write(text),
  writeError: (text) => process.stderr.write(text),
});
