import { readFileSync } from 'node:fs';
import path from 'node:path';
import { parseArgs } from 'node:util';

import type { Context } from '../command.ts';
import { hasNoText } from '../inventory/document-record.ts';
import { type Originals, readOriginals } from '../inventory/originals.ts';
import { groupOf, readAllLayouts } from './branch-layout.ts';
import { checkPrivacy, type Leak, type PushedFile } from './check-privacy.ts';
import { checkValues, findFilesWithValues } from './check-values.ts';
import { type Choice, chooseLayouts, type ChosenLayout, type Places } from './choose-layouts.ts';
import { judgeLayout, readFixedParts } from './compare-texts.ts';
import { type Push, readPush } from './pushed-files.ts';

/** In full, because a local branch can be called `origin/main` too. */
const publicBranch = 'refs/remotes/origin/main';

/**
 * Fails when the new commits, the name of the branch, or a file given besides, contain a part of an original, and also
 * when it cannot know that because an original was not read. An argument such as `refs/heads/x` is a name to check.
 *
 * It also compares amounts and dates, with the originals of the layouts that the touched templates and the touched
 * schemas without a template are for. Those are named once with `--layout <id>`, or `--layout none` when there are no
 * originals.
 */
export async function runPrivacy(args: readonly string[], context: Context): Promise<boolean> {
  const devLoopFolder = path.join(context.privateFolder, 'dev-loop');
  const originals = await readOriginals(devLoopFolder);
  if (originals.records.length === 0) {
    throw new Error('No originals to compare with. Take the inventory of their folder first.');
  }
  const { values, positionals } = parseArgs({
    args: [...args],
    options: { layout: { type: 'string', multiple: true, default: [] } },
    allowPositionals: true,
  });
  const push = readPush(context.workspace, context.publicCommit ?? publicBranch);
  const places = { workspace: context.workspace, devLoopFolder, originals: originals.records };
  const choice = chooseLayouts(places, push, values.layout);
  const files = [...push.files, ...positionals.map((argument) => readArgument(argument))];
  await printChoice(choice, push.schemas, places, context.print);
  printAll(
    context.print,
    'NOT compared with a layout of their own: the amounts and dates in these files. Read them yourself',
    await listNotCompared(files, choice),
  );
  const isClean = await compareAll({ ...push, files }, originals, choice, context.print);
  printWithoutText(originals, devLoopFolder, context.print);
  const isGood = isClean && originals.gaps.length === 0 && choice.unknown.length === 0;
  context.print(
    `${isGood ? 'PASS' : 'FAIL'}. Compared ${String(files.length)} files and messages with ${describe(originals)}`,
  );
  return isGood;
}

/** Prints what the amounts and dates are compared with, because a wrong layout would hide a real amount. */
async function printChoice(
  { layouts, withoutOriginals, unknown }: Choice,
  schemas: readonly string[],
  places: Places,
  print: Context['print'],
): Promise<void> {
  const lines = await Promise.all(
    layouts.map(async (layout) => {
      const noted = layouts.filter(({ owner }) => owner === layout.owner).map(({ id }) => groupOf(id));
      return describeLayout(layout, noted, places);
    }),
  );
  printAll(print, 'Amounts and dates are compared with these layouts. Confirm each', [
    ...lines,
    ...withoutOriginals.map((owner) => `${owner}: nothing, because it was noted that it has no originals`),
  ]);
  printAll(
    print,
    [
      'Name the layout of each once, for all branches: npm run -s dev-loop -- privacy --layout <name>=<id>.',
      'The id is in layouts.md of the batch; write =none only if there are no originals. No amount was compared for',
    ].join('\n'),
    unknown.map((owner) =>
      schemas.includes(owner) ? `${owner}, a schema without a template of the same name` : owner,
    ),
  );
}

/** The files with amounts or dates that no layout of their own was compared with, and why. */
async function listNotCompared(files: readonly PushedFile[], { layouts }: Choice): Promise<string[]> {
  const known = new Set(layouts.map(({ owner }) => owner));
  const open = files.filter(({ owners = [] }) =>
    // A layout without an owner was named for a branch, and so for the files that belong to nothing.
    owners.length === 0 ? !known.has(undefined) : owners.every((owner) => !known.has(owner)),
  );
  const found = await findFilesWithValues(open);
  const lines = found.map(({ file, owners = [] }) =>
    owners.length === 0
      ? `${file}: belongs to no single template or schema`
      : `${file}: no layout is noted for ${owners.join(', ')}`,
  );
  return [...new Set(lines)];
}

async function describeLayout(
  { owner, id, documents }: ChosenLayout,
  noted: readonly string[],
  { workspace, devLoopFolder, originals }: Places,
): Promise<string> {
  const line = `${owner ?? 'this branch'}: ${id}, ${String(documents.length)} files`;
  if (owner === undefined) {
    return line;
  }
  const fixed = await readFixedParts(workspace, owner);
  if (fixed.texts.size === 0) {
    return `${line}. Too few samples to tell whether it is the right one`;
  }
  const others = [...readAllLayouts(devLoopFolder, originals)].filter(([other]) => !noted.includes(other));
  return `${line}, ${judgeLayout(fixed, documents, others)}`;
}

/** Prints everything that the push has in common with the originals, and returns whether there is nothing. */
async function compareAll(
  { files, publicTexts, allowLists }: Push,
  { records, gaps }: Originals,
  { layouts }: Choice,
  print: Context['print'],
): Promise<boolean> {
  const { leaks, pictures } = await checkPrivacy(files, records, {
    texts: publicTexts,
    lists: allowLists,
    files: new Set(
      allowLists.flatMap(({ lines }) => lines).flatMap((line) => /^file ([\da-f]{64}) /.exec(line)?.[1] ?? []),
    ),
  });
  const documents = layouts.flatMap((layout) => layout.documents);
  const values = await checkValues(files, documents, allowLists);
  for (const { file, added } of allowLists) {
    printAll(print, `Newly allowed in ${file}, so not reported. Judge each line`, added);
  }
  printAll(print, 'Look at each picture; its text is not checked', pictures);
  printAll(print, 'Common amounts that the layout has too. Judge each', groupByValue(values.doubts));
  printAll(print, 'Take the inventory again. Not every original was compared', gaps);
  const all = [...leaks, ...values.leaks];
  printAll(
    print,
    'Found in an original. Reword or invent first; allow only labels, fixed design text or the issuer',
    all.map(({ file, kind, found }) => `${file}: ${kind}: ${found}`),
  );
  return all.length === 0;
}

function groupByValue(leaks: readonly Leak[]): string[] {
  const groups = Map.groupBy(leaks, ({ found }) => found);
  return Array.from(groups, ([value, all]) => `${value}: ${[...new Set(all.map(({ file }) => file))].join(', ')}`);
}

function readArgument(argument: string): PushedFile {
  return argument.startsWith('refs/')
    ? { file: 'name of the branch', isLabel: true, bytes: Buffer.from(argument) }
    : { file: argument, bytes: readFileSync(argument) };
}

function printAll(print: Context['print'], title: string, lines: readonly string[]): void {
  if (lines.length > 0) {
    print([`${title}:`, ...lines.map((line) => `  ${line}`), ''].join('\n'));
  }
}

/** Tells only the number, because the inventory sorts no document without text into a layout. */
function printWithoutText({ records }: Originals, devLoopFolder: string, print: Context['print']): void {
  const count = records.filter((record) => hasNoText(record)).length;
  if (count === 0) {
    return;
  }
  const lists = path.join(devLoopFolder, '*/layouts.md');
  print(
    `${String(count)} originals hold no readable text and were NOT compared; compare them by eye. They are under "Set aside" in ${lists}\n`,
  );
}

function describe({ records, folders }: Originals): string {
  const unread = records.filter((record) => hasNoText(record));
  return [
    `${String(records.length)} originals, ${String(unread.length)} of which have no readable text, from:`,
    ...folders.map((folder) => `  ${folder}`),
  ].join('\n');
}
