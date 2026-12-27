import { readFileSync } from 'node:fs';

import { listTemplates } from '@generator/core';
import { renderPdf } from '@generator/renderer';

import { runCli } from './cli';
import { writeWholeFile } from './write-whole-file';

process.exitCode = await runCli(process.argv.slice(2), {
  templates: listTemplates(),
  // The decoder drops the byte order mark that some Windows programs write and JSON does not allow.
  readFile: (file) => new TextDecoder('utf-8', { fatal: true }).decode(readFileSync(file)),
  writeFile: writeWholeFile,
  renderPdf,
  writeOutput: (text) => process.stdout.write(text),
  writeError: (text) => process.stderr.write(text),
});
