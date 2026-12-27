import type { DocumentRecord } from './document-record.ts';

/**
 * How alike two groups must be to become one, from 0 to 1. Chosen on a private inventory of 828 files that had been
 * sorted by other means: a lower value joins designs of one program, a higher one splits a design by its options.
 */
const minimumSimilarity = 0.15;
const longestLabel = 40;

/**
 * Sorts documents into layouts. Two documents are alike when they share texts in the same type size on their first
 * page. A text counts more the fewer documents have it, so the name of the owner on every document counts little, and a
 * text of one document alone not at all. Digits are ignored.
 */
export function groupDocuments(documents: readonly DocumentRecord[]): DocumentRecord[][] {
  const entries = documents.map((document) => {
    const group: Group = { documents: [document], similarities: new Map() };
    return { group, labels: labelsOf(document) };
  });
  const weights = weigh(entries.map(({ labels }) => labels));
  for (const [index, { group, labels }] of entries.entries()) {
    const others = entries.slice(index + 1);
    for (const other of others) {
      const similar = compareLabels(labels, other.labels, weights);
      if (similar > 0) {
        setSimilarity(group, other.group, similar);
      }
    }
  }
  const groups = mergeGroups(new Set(entries.map(({ group }) => group)));
  // In the order given, so that a group starts with the same document in every run.
  return groups.map((group) => documents.filter((document) => group.documents.includes(document)));
}

/** Documents that belong together, and how alike the other groups are; those without anything in common are missing. */
interface Group {
  readonly documents: DocumentRecord[];
  readonly similarities: Map<Group, number>;
}

function labelsOf({ texts, paper }: DocumentRecord): Set<string> {
  const labels = texts
    .filter(({ page }) => page === 1)
    .map(({ size, text }) => ({ size: Math.round(size), label: normalizeLabel(text) }))
    .filter(({ label }) => label.length > 1)
    .map(({ size, label }) => `${label} ${String(size)}`);
  return new Set([...labels, `paper ${paper.map((length) => Math.round(length / 5)).join(' ')}`]);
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

function weigh(documents: readonly ReadonlySet<string>[]): Map<string, number> {
  const uses = Map.groupBy(
    documents.flatMap((labels) => [...labels]),
    (label) => label,
  );
  return new Map(
    Array.from(uses, ([label, { length }]) => [label, length === 1 ? 0 : Math.log(documents.length / length)]),
  );
}

/** The weight of the common labels as a share of the weight of all labels. */
function compareLabels(
  left: ReadonlySet<string>,
  right: ReadonlySet<string>,
  weights: ReadonlyMap<string, number>,
): number {
  const sum = (labels: ReadonlySet<string>): number =>
    labels.values().reduce((total, label) => total + (weights.get(label) ?? 0), 0);
  const common = sum(left.intersection(right));
  return common === 0 ? 0 : common / sum(left.union(right));
}

/** Joins the two most similar groups again and again. The similarity of groups is the average of their members'. */
function mergeGroups(groups: Set<Group>): Group[] {
  for (let pair = findClosest(groups); pair !== undefined; pair = findClosest(groups)) {
    const [kept, moved] = pair;
    const [keptCount, movedCount] = [kept.documents.length, moved.documents.length];
    groups.delete(moved);
    moved.similarities.delete(kept);
    kept.similarities.delete(moved);
    const others = new Set([...kept.similarities.keys(), ...moved.similarities.keys()]);
    for (const other of others) {
      const [toKept = 0, toMoved = 0] = [kept.similarities.get(other), moved.similarities.get(other)];
      other.similarities.delete(moved);
      setSimilarity(kept, other, (toKept * keptCount + toMoved * movedCount) / (keptCount + movedCount));
    }
    kept.documents.push(...moved.documents);
  }
  return [...groups];
}

function setSimilarity(left: Group, right: Group, similar: number): void {
  left.similarities.set(right, similar);
  right.similarities.set(left, similar);
}

function findClosest(groups: ReadonlySet<Group>): [Group, Group] | undefined {
  let closest: [Group, Group] | undefined;
  let highest = 0;
  for (const group of groups) {
    for (const [other, similar] of group.similarities) {
      closest = similar > highest ? [group, other] : closest;
      highest = Math.max(similar, highest);
    }
  }
  return highest < minimumSimilarity ? undefined : closest;
}
