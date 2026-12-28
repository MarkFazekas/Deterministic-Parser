import { readFileSync } from 'node:fs';
import path from 'node:path';
import { parseArgs } from 'node:util';

import type { Context } from '../command.ts';
import type { DocumentRecord } from '../inventory/document-record.ts';
import { type Originals, readOriginals } from '../inventory/originals.ts';
import { readLayout, recallLayouts, rememberLayouts, splitLayouts } from './branch-layout.ts';
import { checkPrivacy, type Leak, type PushedFile } from './check-privacy.ts';
import { checkValues } from './check-values.ts';
import { type Push, readPush } from './pushed-files.ts';

/**
 * Fails when the new commits, the name of the branch, or a file given besides, contain a part of an original, and also
 * when it cannot know that because an original was not read. An argument such as `refs/heads/x` is a name to check.
 *
 * With `--layout <id>` it also compares amounts and dates, with the originals of that layout. The branch remembers it,
 * so the push check does the same. A branch with a new template has to name its layout.
 */
export async function runPrivacy(args: readonly string[], context: Context): Promise<boolean> {
  const devLoopFolder = path.join(context.privateFolder, 'dev-loop');
  const originals = readOriginals(devLoopFolder);
  if (originals.records.length === 0) {
    throw new Error('No originals to compare with. Take the inventory of their folder first.');
  }
  const { values, positionals } = parseArgs({
    args: [...args],
    options: { layout: { type: 'string' } },
    allowPositionals: true,
  });
  const layouts = values.layout === undefined ? recallLayouts(context.workspace) : splitLayouts(values.layout);
  const documents = layouts.flatMap((layout) => readLayout(devLoopFolder, layout, originals.records));
  rememberLayouts(context.workspace, layouts);
  const push = readPush(context.workspace, 'origin/main');
  const files = [...push.files, ...positionals.map((argument) => readArgument(argument))];
  const isClean = await compareAll({ ...push, files }, originals, documents, context.print);
  const isGood = isClean && originals.gaps.length === 0;
  context.print(
    `${isGood ? 'PASS' : 'FAIL'}. Compared ${String(files.length)} files and messages with ${describe(originals)}`,
  );
  return isGood;
}

/** Prints everything that the push has in common with the originals, and returns whether it may become public. */
async function compareAll(
  { files, publicTexts, allowLists, newTemplates }: Push,
  { records, gaps }: Originals,
  layout: readonly DocumentRecord[],
  print: Context['print'],
): Promise<boolean> {
  const { leaks, pictures } = await checkPrivacy(files, records, {
    texts: publicTexts,
    lists: allowLists,
    files: new Set(
      allowLists.flatMap(({ lines }) => lines).flatMap((line) => /^file ([\da-f]{64}) /.exec(line)?.[1] ?? []),
    ),
  });
  const values = await checkValues(files, layout, allowLists);
  const unknown = layout.length === 0 ? newTemplates : [];
  for (const { file, added } of allowLists) {
    printAll(print, `Newly allowed in ${file}, so not reported. Judge each line`, added);
  }
  printAll(print, 'Look at each picture; its text is not checked', pictures);
  printAll(print, 'Common amounts that the layout has too. Judge each', groupByValue(values.doubts));
  printAll(print, 'Run this once with --layout <id>, because no amount was compared for', unknown);
  printAll(print, 'Take the inventory again. Not every original was compared', gaps);
  const all = [...leaks, ...values.leaks];
  printAll(
    print,
    'Found in an original. Reword or invent first; allow only labels, fixed design text or the issuer',
    all.map(({ file, kind, found }) => `${file}: ${kind}: ${found}`),
  );
  return all.length === 0 && unknown.length === 0;
}

function groupByValue(leaks: readonly Leak[]): string[] {
  const groups = Map.groupBy(leaks, ({ found }) => found);
  return Array.from(groups, ([value, all]) => `${value}: ${[...new Set(all.map(({ file }) => file))].join(', ')}`);
}

function readArgument(argument: string): PushedFile {
  return argument.startsWith('refs/')
    ? { file: 'name of the branch', bytes: Buffer.from(argument) }
    : { file: argument, bytes: readFileSync(argument) };
}

function printAll(print: Context['print'], title: string, lines: readonly string[]): void {
  if (lines.length > 0) {
    print([`${title}:`, ...lines.map((line) => `  ${line}`), ''].join('\n'));
  }
}

function describe({ records, folders }: Originals): string {
  const unread = records.filter(({ setAside, texts }) => setAside !== undefined && texts.length === 0);
  return [
    `${String(records.length)} originals, ${String(unread.length)} of which have no readable text, from:`,
    ...folders.map((folder) => `  ${folder}`),
  ].join('\n');
}
