import { listTemplates } from '@generator/core';

import { runCli } from './cli';

process.exitCode = runCli(process.argv.slice(2), {
  templates: listTemplates(),
  writeOutput: (text) => process.stdout.write(text),
  writeError: (text) => process.stderr.write(text),
});
