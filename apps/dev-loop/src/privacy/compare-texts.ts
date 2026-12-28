import { globSync, readFileSync } from 'node:fs';
import path from 'node:path';

import { type DocumentRecord, readRecord } from '../inventory/document-record.ts';
import { normalizeLabel } from '../inventory/group-documents.ts';

/** Shorter labels are units and the like. */
const shortestLabel = 3;

/**
 * The share of the fixed texts of a template that its layout has too. Fixed are those in more than one sample. Missing
 * when the template has too few samples to tell.
 */
export async function shareFixedTexts(
  workspace: string,
  template: string,
  layout: readonly DocumentRecord[],
): Promise<number | undefined> {
  const folder = path.join(workspace, 'libs/generator/templates', template, 'samples');
  const files = globSync('*/output.pdf', { cwd: folder });
  const samples = await Promise.all(files.map(async (file) => readRecord(file, readFileSync(path.join(folder, file)))));
  const counts = new Map<string, number>();
  const labelsOfSamples = samples.flatMap((sample) => [...listLabels([sample])]);
  for (const label of labelsOfSamples) {
    counts.set(label, (counts.get(label) ?? 0) + 1);
  }
  const fixed = counts
    .entries()
    .filter(([, count]) => count > 1)
    .map(([label]) => label);
  const labels = new Set(fixed);
  return labels.size === 0 ? undefined : labels.intersection(listLabels(layout)).size / labels.size;
}

function listLabels(documents: readonly DocumentRecord[]): Set<string> {
  const labels = documents.flatMap(({ texts }) => texts.map(({ text }) => normalizeLabel(text)));
  return new Set(labels.filter((label) => label.length >= shortestLabel));
}
