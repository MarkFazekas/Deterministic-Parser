import { globSync, readFileSync } from 'node:fs';
import path from 'node:path';

import { type DocumentRecord, readRecord } from '../inventory/document-record.ts';
import { normalizeLabel } from '../inventory/group-documents.ts';
import { casesFolder } from '../schema-files.ts';
import { templatesFolder } from '../template-folder.ts';

/** Shorter labels are units and the like. */
const shortestLabel = 3;

/** The fixed texts of a template, or of a schema without one: those in more than one sample or case. */
export async function readFixedTexts(workspace: string, name: string): Promise<ReadonlySet<string>> {
  const ownSamples = globSync(`${templatesFolder}/${name}/samples/*/output.pdf`, { cwd: workspace });
  const files =
    ownSamples.length > 0 ? ownSamples : globSync(`${casesFolder}/${name}/*/document.pdf`, { cwd: workspace });
  const samples = await Promise.all(
    files.map(async (file) => readRecord(file, readFileSync(path.join(workspace, file)))),
  );
  const counts = new Map<string, number>();
  const labelsOfSamples = samples.flatMap((sample) => [...listLabels([sample])]);
  for (const label of labelsOfSamples) {
    counts.set(label, (counts.get(label) ?? 0) + 1);
  }
  const fixed = counts
    .entries()
    .filter(([, count]) => count > 1)
    .map(([label]) => label);
  return new Set(fixed);
}

/**
 * Tells how many of the fixed texts a layout has, and warns when another one has more. No limit can tell, because a
 * right layout can have few of them.
 */
export function judgeLayout(
  fixed: ReadonlySet<string>,
  layout: readonly DocumentRecord[],
  others: readonly (readonly [id: string, documents: readonly DocumentRecord[]])[],
): string {
  const countIn = (documents: readonly DocumentRecord[]): number => fixed.intersection(listLabels(documents)).size;
  const format = (count: number): string => `${String(Math.round((count / fixed.size) * 100))}%`;
  const count = countIn(layout);
  const [best] = others
    .map(([id, documents]) => ({ id, count: countIn(documents) }))
    .filter((other) => other.count > count)
    .toSorted((left, right) => right.count - left.count);
  const found = `with ${format(count)} of its fixed texts`;
  const better = best === undefined ? '' : `${best.id} has ${format(best.count)}`;
  if (count === 0) {
    // Such as originals in another language, when a wrong layout can share a few words.
    return [`${found}. This cannot tell whether it is the right one`, better].filter(Boolean).join('; ');
  }
  return better === '' ? found : `${found}. WARNING: ${better}, so this is the wrong layout or not the only one`;
}

function listLabels(documents: readonly DocumentRecord[]): Set<string> {
  const labels = documents.flatMap(({ texts }) => texts.map(({ text }) => normalizeLabel(text)));
  return new Set(labels.filter((label) => label.length >= shortestLabel));
}
