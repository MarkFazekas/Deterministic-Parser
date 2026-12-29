import { globSync, readFileSync } from 'node:fs';
import path from 'node:path';

import { type DocumentRecord, readRecord } from '../inventory/document-record.ts';
import { normalizeLabel } from '../inventory/group-documents.ts';
import { casesFolder } from '../schema-files.ts';
import { templatesFolder } from '../template-folder.ts';

/** Shorter labels are units and the like. */
const shortestLabel = 3;

/** What stays the same in a design: the labels, and the places of its texts, which a translation keeps. */
export interface FixedParts {
  readonly texts: ReadonlySet<string>;
  readonly places: ReadonlySet<string>;
}

/** The fixed parts of a template, or of a schema without one: those in more than one sample or case. */
export async function readFixedParts(workspace: string, name: string): Promise<FixedParts> {
  const ownSamples = globSync(`${templatesFolder}/${name}/samples/*/output.pdf`, { cwd: workspace });
  const files =
    ownSamples.length > 0 ? ownSamples : globSync(`${casesFolder}/${name}/*/document.pdf`, { cwd: workspace });
  const samples = await Promise.all(
    files.map(async (file) => readRecord(file, readFileSync(path.join(workspace, file)))),
  );
  return {
    texts: findRepeated(samples.map((sample) => listLabels([sample]))),
    places: findRepeated(samples.map((sample) => listPlaces([sample]))),
  };
}

function findRepeated(samples: readonly ReadonlySet<string>[]): Set<string> {
  const counts = new Map<string, number>();
  const partsOfSamples = samples.flatMap((parts) => [...parts]);
  for (const part of partsOfSamples) {
    counts.set(part, (counts.get(part) ?? 0) + 1);
  }
  const repeated = counts
    .entries()
    .filter(([, count]) => count > 1)
    .map(([part]) => part);
  return new Set(repeated);
}

/**
 * Tells how many of the fixed texts a layout has, and warns when another one has more of the texts and places together.
 * No limit can tell, because a right layout can have few of the texts. If it is in another language, others can have
 * more of them, and only the places show that it can be the right one.
 */
export function judgeLayout(
  { texts, places }: FixedParts,
  layout: readonly DocumentRecord[],
  others: readonly (readonly [id: string, documents: readonly DocumentRecord[]])[],
): string {
  const countIn = (documents: readonly DocumentRecord[]): Counts => {
    const count = texts.intersection(listLabels(documents)).size;
    return { texts: count, all: count + places.intersection(listPlaces(documents)).size };
  };
  const counts = countIn(layout);
  const countsOfOthers = others.map(([id, documents]) => ({ id, ...countIn(documents) }));
  const found = `with ${formatShare(counts.texts, texts.size)} of its fixed texts`;
  const closer = findMost(countsOfOthers, counts, 'all');
  if (closer !== undefined && counts.texts > 0) {
    const size = texts.size + places.size;
    return `${found}. WARNING: ${closer.id} has ${formatShare(closer.all, size)} of its texts and places and this one ${formatShare(counts.all, size)}, so this is the wrong layout or not the only one`;
  }
  const better = findMost(countsOfOthers, counts, 'texts');
  if (better === undefined && counts.texts > 0) {
    return found;
  }
  // Such as originals in another language, when a wrong layout can share a few words.
  const named = better === undefined ? '' : `; ${better.id} has ${formatShare(better.texts, texts.size)}`;
  return `${found}. This cannot tell whether it is the right one${named}`;
}

/** How many of the fixed texts a layout has, and how many of the texts and places together. */
interface Counts {
  readonly texts: number;
  readonly all: number;
}

/** The layout with the most, if it has more than the given one. */
function findMost<Other extends Counts>(others: readonly Other[], own: Counts, key: keyof Counts): Other | undefined {
  return others.filter((other) => other[key] > own[key]).toSorted((left, right) => right[key] - left[key])[0];
}

function formatShare(count: number, all: number): string {
  return `${String(Math.round((count / all) * 100))}%`;
}

function listLabels(documents: readonly DocumentRecord[]): Set<string> {
  const labels = documents.flatMap(({ texts }) => texts.map(({ text }) => normalizeLabel(text)));
  return new Set(labels.filter((label) => label.length >= shortestLabel));
}

/** Where the texts start, to two points, with their type size. */
function listPlaces(documents: readonly DocumentRecord[]): Set<string> {
  const places = documents.flatMap(({ texts }) =>
    texts.map(({ page, x, y, size }) => [page, Math.round(x / 2), Math.round(y / 2), Math.round(size)].join(' ')),
  );
  return new Set(places);
}
