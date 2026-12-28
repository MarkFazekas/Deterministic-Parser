import { globSync, readFileSync } from 'node:fs';
import path from 'node:path';

import type { DocumentRecord } from '../inventory/document-record.ts';
import { runGit } from '../run-git.ts';

/** The layouts that a branch was checked with before, so that the push check knows them too. */
export function recallLayouts(repository: string): string[] {
  const key = keyOf(repository);
  const known = key === undefined ? '' : runGit(repository, 'config', '--default', '', '--get', key).toString('utf8');
  return splitLayouts(known.trim());
}

/** Notes the layouts of a branch in the configuration of the clone. It goes away with the branch. */
export function rememberLayouts(repository: string, layouts: readonly string[]): void {
  const key = keyOf(repository);
  if (key !== undefined && layouts.length > 0) {
    runGit(repository, 'config', key, layouts.join(','));
  }
}

/** Reads `d48d09e3,adc699b7`, or `none`. */
export function splitLayouts(text: string): string[] {
  return text.split(',').filter((layout) => layout !== '' && layout !== 'none');
}

/** The originals of a layout as the inventory sorted them. A part of a split group, `<id>-a`, means the whole group. */
export function readLayout(
  devLoopFolder: string,
  layout: string,
  originals: readonly DocumentRecord[],
): DocumentRecord[] {
  const id = layout.replace(/-[a-z]$/, '');
  const files = /^[\da-f]{8}$/.test(id) ? globSync(`*/layouts/${id}.md`, { cwd: devLoopFolder }) : [];
  const lines = files.flatMap((file) => readFileSync(path.join(devLoopFolder, file), 'utf8').split('\n'));
  const documents = originals.filter(({ file }) => lines.some((line) => line.endsWith(`: ${file}`)));
  if (documents.length === 0) {
    throw new Error(`No originals of a layout ${layout}. Take its name from layouts.md of the batch.`);
  }
  return documents;
}

/** No key for a commit without a branch. */
function keyOf(repository: string): string | undefined {
  const branch = runGit(repository, 'rev-parse', '--abbrev-ref', 'HEAD').toString('utf8').trim();
  return branch === 'HEAD' ? undefined : `branch.${branch}.devLoopLayout`;
}
