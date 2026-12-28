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
  untilStopped,
  writeOutput: (text) => process.stdout.write(text),
  writeError: (text) => process.stderr.write(text),
});

function untilStopped(): Promise<void> {
  return new Promise((resolve) => {
    for (const signal of ['SIGINT', 'SIGTERM', 'SIGHUP'] as const) {
      process.once(signal, () => {
        resolve();
      });
    }
  });
}
