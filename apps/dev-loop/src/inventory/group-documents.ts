import type { DocumentRecord } from './document-record.ts';

/**
 * How alike two groups must be to become one, from 0 to 1. Chosen on a private inventory of 828 files that had been
 * sorted by other means: a lower value joins different designs, a higher one splits a design by its options.
 */
const minimumSimilarity = { wording: 0.15, columns: 0.2 } as const;
const longestLabel = 40;

/** A layout as the documents of each wording. Several wordings are languages, or states of the design. */
export type LayoutGroup = readonly (readonly DocumentRecord[])[];

/**
 * Sorts documents into layouts by their first page: first those with the same texts, then the groups whose texts start
 * at the same places, whatever the language.
 */
export function groupDocuments(documents: readonly DocumentRecord[]): LayoutGroup[] {
  const wordings = joinSimilar(
    documents.map((document) => [document]),
    labelsOf,
    minimumSimilarity.wording,
  ).map((wording) => wording.flat());
  return joinSimilar(wordings, columnsOf, minimumSimilarity.columns);
}

/** The texts with their type size. Digits are ignored. */
function labelsOf({ texts, paper }: DocumentRecord): string[] {
  const labels = texts
    .filter(({ page }) => page === 1)
    .map(({ size, text }) => ({ size: Math.round(size), label: normalizeLabel(text) }))
    .filter(({ label }) => label.length > 1)
    .map(({ size, label }) => `${label} ${String(size)}`);
  return [...labels, describePaper(paper)];
}

/** The left edges of the texts with their type size. */
function columnsOf({ texts, paper }: DocumentRecord): string[] {
  const columns = texts
    .filter(({ page }) => page === 1)
    .map(({ x, size }) => `${String(Math.round(x / 2))} ${String(Math.round(size))}`);
  return [...columns, describePaper(paper)];
}

function describePaper(paper: readonly number[]): string {
  return `paper ${paper.map((length) => Math.round(length / 5)).join(' ')}`;
}

/** A text without what changes from document to document or from program to program. */
export function normalizeLabel(text: string): string {
  return text
    .toLowerCase()
    .replaceAll(/\d+/g, '')
    .replaceAll(/[^\p{L}\p{N}]+/gu, ' ')
    .trim()
    .slice(0, longestLabel);
}

/** A set of parts that belong together, and how alike the other sets are; those with nothing in common are missing. */
interface Group {
  readonly parts: (readonly DocumentRecord[])[];
  readonly size: number;
  readonly similarities: Map<Group, number>;
}

/**
 * Joins parts that have many features in common. A feature counts more the fewer documents have it, so the name of the
 * owner on every document counts little, and a feature of one document alone not at all.
 */
function joinSimilar(
  parts: readonly (readonly DocumentRecord[])[],
  featuresOf: (document: DocumentRecord) => string[],
  minimum: number,
): (readonly DocumentRecord[])[][] {
  const entries = parts.map((part) => {
    const group: Group = { parts: [part], size: part.length, similarities: new Map() };
    return { group, features: part.map((document) => new Set(featuresOf(document))) };
  });
  const weights = weigh(entries.flatMap(({ features }) => features));
  for (const [index, { group, features }] of entries.entries()) {
    const others = entries.slice(index + 1);
    for (const other of others) {
      const similar = compareAll(features, other.features, weights);
      if (similar > 0) {
        setSimilarity(group, other.group, similar);
      }
    }
  }
  const groups = mergeGroups(new Set(entries.map(({ group }) => group)), minimum);
  // In the order given, so that a group starts with the same document in every run.
  return groups.map((group) => parts.filter((part) => group.parts.includes(part)));
}

function weigh(documents: readonly ReadonlySet<string>[]): Map<string, number> {
  const uses = Map.groupBy(
    documents.flatMap((features) => [...features]),
    (feature) => feature,
  );
  return new Map(
    Array.from(uses, ([feature, { length }]) => [feature, length === 1 ? 0 : Math.log(documents.length / length)]),
  );
}

/** The average similarity of the documents of two parts. */
function compareAll(
  left: readonly ReadonlySet<string>[],
  right: readonly ReadonlySet<string>[],
  weights: ReadonlyMap<string, number>,
): number {
  const sum = left
    .flatMap((features) => right.map((others) => compareFeatures(features, others, weights)))
    .reduce((total, similar) => total + similar, 0);
  return sum / (left.length * right.length);
}

/** The weight of the common features as a share of the weight of all features. */
function compareFeatures(
  left: ReadonlySet<string>,
  right: ReadonlySet<string>,
  weights: ReadonlyMap<string, number>,
): number {
  const sum = (features: ReadonlySet<string>): number =>
    features.values().reduce((total, feature) => total + (weights.get(feature) ?? 0), 0);
  const common = sum(left.intersection(right));
  return common === 0 ? 0 : common / sum(left.union(right));
}

/** Joins the two most similar groups again and again. The similarity of groups is the average of their documents'. */
function mergeGroups(groups: Set<Group>, minimum: number): Group[] {
  for (let pair = findClosest(groups, minimum); pair !== undefined; pair = findClosest(groups, minimum)) {
    const [left, right] = pair;
    const joined: Group = {
      parts: [...left.parts, ...right.parts],
      size: left.size + right.size,
      similarities: new Map(),
    };
    const others = new Set([...left.similarities.keys(), ...right.similarities.keys()]).difference(new Set(pair));
    for (const other of others) {
      const [toLeft = 0, toRight = 0] = [left.similarities.get(other), right.similarities.get(other)];
      other.similarities.delete(left);
      other.similarities.delete(right);
      setSimilarity(joined, other, (toLeft * left.size + toRight * right.size) / joined.size);
    }
    groups.delete(left);
    groups.delete(right);
    groups.add(joined);
  }
  return [...groups];
}

function setSimilarity(left: Group, right: Group, similar: number): void {
  left.similarities.set(right, similar);
  right.similarities.set(left, similar);
}

function findClosest(groups: ReadonlySet<Group>, minimum: number): [Group, Group] | undefined {
  let closest: [Group, Group] | undefined;
  let highest = 0;
  for (const group of groups) {
    for (const [other, similar] of group.similarities) {
      closest = similar > highest ? [group, other] : closest;
      highest = Math.max(similar, highest);
    }
  }
  return highest < minimum ? undefined : closest;
}
