import { globSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import type { Context } from '../command.ts';
import { checkFolder } from '../inventory/originals.ts';
import { countStatuses, describeStatuses, layoutOf, type LayoutsByFile } from './describe-statuses.ts';
import { defaultLimits, findOriginals, type Original, parseOriginals, prepareAnswers } from './parse-folder.ts';
import { shippedParser } from './run-parser.ts';

/**
 * Runs the parser over a folder, or over one layout of its inventory, and sorts the originals by status. Prints only
 * counts. Continues where the last run stopped, and starts again after a change of the parser.
 */
export async function runParse(
  args: readonly string[],
  context: Context,
  limits = defaultLimits,
  parser = shippedParser(context.workspace),
): Promise<boolean> {
  const { folder, layout } = readArguments(args);
  const batch = path.join(context.privateFolder, 'dev-loop', path.basename(path.resolve(folder)));
  checkFolder(batch, folder);
  const all = findOriginals(folder);
  const layouts = readLayouts(batch, all);
  const originals = layout === undefined ? all : all.filter((original) => layoutOf(original, layouts) === layout);
  if (originals.length === 0) {
    throw new Error(`Nothing to parse in ${layout === undefined ? 'the folder' : 'this layout of the inventory'}.`);
  }
  const answers = prepareAnswers(batch, context.workspace);
  const { parsed, remaining } = await parseOriginals({ folder, originals, answers }, parser, limits);
  if (remaining > 0) {
    context.print(`${String(remaining)} originals are left. Run the same command again.`);
    return false;
  }
  const overview = path.join(answers, layout === undefined ? 'statuses.md' : `statuses-${layout}.md`);
  writeFileSync(overview, describeStatuses(parsed, layouts));
  context.print(`${countStatuses(parsed)}\n\nBy layout, and what is not complete: ${overview}`);
  return true;
}

function readArguments([folder, layout, ...others]: readonly string[]): { folder: string; layout?: string } {
  if (folder === undefined || others.length > 0) {
    throw new Error('Expected: <folder with documents> [layout]');
  }
  return { folder, ...(layout !== undefined && { layout }) };
}

/** Reads which files the inventory put into each layout; nothing before the first inventory. */
function readLayouts(batch: string, originals: readonly Original[]): LayoutsByFile {
  const known = new Set(originals.flatMap(({ files }) => files));
  const entries = globSync('layouts/*.md', { cwd: batch }).flatMap((file) => {
    const lines = readFileSync(path.join(batch, file), 'utf8').split('\n');
    const names = lines.filter((line) => line.startsWith('- ')).flatMap((line) => findKnownEnd(line, known) ?? []);
    return names.map((name): [string, string] => [name, path.parse(file).name]);
  });
  return new Map(entries);
}

/**
 * Finds the file at the end of a line such as `- 2026-12, 1 p., 595.3 x 841.9, Producer: folder/file.pdf`. The names of
 * the producer and of the file may have a colon too.
 */
function findKnownEnd(line: string, known: ReadonlySet<string>): string | undefined {
  return Array.from(line.matchAll(/: /g), ({ index }) => line.slice(index + 2)).find((end) => known.has(end));
}
