import path from 'node:path';

import type { Command } from './command.ts';
import { runCompare, runInventory, runMeasure, runScaffold } from './commands.ts';
import { runParse } from './parse/run-parse.ts';
import { runPrivacy } from './privacy/run-privacy.ts';
import { findPrivateFolder } from './private-folder.ts';

const usage = `Usage: npm run -s dev-loop -- <command>

  parse <folder> [layout]    Run the parser over documents and sort them by status; run again to continue
  inventory <folder>         Sort documents into layouts; run again to continue
  measure <pdf>              Print texts, fonts, colours, lines and images with their places
  compare <original> <ours>  Compare two PDFs; fails beyond the limits
  scaffold <template>        Write and register an empty template version
  privacy [--layout [<template>=]<id>] [file...]
                             Fail if the new commits, or these files, contain a part of an original, or an amount or a
                             date of the layout that a touched template copies. Name the layout of a template once;
                             none stands for a template without originals

Everything that shows a part of an original is written to private/dev-loop of the main clone.`;

const commands: ReadonlyMap<string | undefined, Command> = new Map<string, Command>([
  ['parse', runParse],
  ['inventory', runInventory],
  ['measure', runMeasure],
  ['compare', runCompare],
  ['scaffold', runScaffold],
  ['privacy', runPrivacy],
]);

const [name, ...args] = process.argv.slice(2);
const command = commands.get(name);
const print = (text: string): void => {
  process.stdout.write(`${text}\n`);
};
if (command === undefined) {
  print(usage);
  process.exitCode = name === undefined || name === 'help' ? 0 : 2;
} else {
  const workspace = path.join(import.meta.dirname, '../../..');
  const context = {
    workspace,
    privateFolder: findPrivateFolder(workspace),
    publicCommit: process.env['PRIVACY_PUBLIC_COMMIT'],
    print,
  };
  try {
    process.exitCode = (await command(args, context)) ? 0 : 1;
  } catch (error) {
    print(String(error));
    process.exitCode = 2;
  }
}
