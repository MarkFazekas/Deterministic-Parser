import { readFileSync } from 'node:fs';
import path from 'node:path';

import type { Context } from '../command.ts';
import { type Originals, readOriginals } from '../inventory/originals.ts';
import { checkPrivacy, type PushedFile } from './check-privacy.ts';
import { readPush } from './pushed-files.ts';

/**
 * Fails when the new commits, the name of the branch, or a file given besides, contain a part of an original, and also
 * when it cannot know that because an original was not read. An argument such as `refs/heads/x` is a name to check.
 */
export async function runPrivacy(
  args: readonly string[],
  { workspace, privateFolder, print }: Context,
): Promise<boolean> {
  const originals = readOriginals(path.join(privateFolder, 'dev-loop'));
  if (originals.records.length === 0) {
    throw new Error('No originals to compare with. Take the inventory of their folder first.');
  }
  const { files, publicTexts, allowList } = readPush(workspace, 'origin/main');
  const all = [...files, ...args.map((argument) => readArgument(argument))];
  const { leaks, pictures } = await checkPrivacy(all, originals.records, {
    texts: [...publicTexts, ...allowList.lines],
    files: new Set(allowList.lines.flatMap((line) => /^file ([\da-f]{64}) /.exec(line)?.[1] ?? [])),
  });
  printAll(print, 'Newly allowed, so not reported. Judge each line', allowList.added);
  printAll(print, 'Look at each picture; its text is not checked', pictures);
  printAll(print, 'Take the inventory again. Not every original was compared', originals.gaps);
  printAll(
    print,
    'Found in an original. Reword or invent first; allow only labels, fixed design text or the issuer',
    leaks.map(({ file, kind, found }) => `${file}: ${kind}: ${found}`),
  );
  const isGood = leaks.length === 0 && originals.gaps.length === 0;
  print(`${isGood ? 'PASS' : 'FAIL'}. Compared ${String(all.length)} files and messages with ${describe(originals)}`);
  return isGood;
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
