import type { DocumentRecord } from './document-record.ts';
import { groupDocuments, type LayoutGroup, normalizeLabel } from './group-documents.ts';

/** One layout of the batch. */
export interface Layout {
  /** Stays the same while the first document by name stays in the group. */
  readonly id: string;
  /** Template version whose samples look like it, such as `invoice/wise-web/0001`. */
  readonly template?: string;
  /** Newest first, without copies. */
  readonly documents: readonly DocumentRecord[];
  /** The same documents, those with the same wording together: languages, or states of the design. */
  readonly wordings: LayoutGroup;
}

/** A committed sample PDF of a template, read like any other document. */
export interface TemplateSample {
  readonly template: string;
  readonly record: DocumentRecord;
}

/** The result of the inventory. */
export interface Inventory {
  readonly layouts: readonly Layout[];
  readonly setAside: readonly DocumentRecord[];
  /** Files with the same bytes as another one. */
  readonly copies: number;
}

/** Sorts the documents of a batch into layouts, the largest first, and names the templates that cover them. */
export function takeInventory(records: readonly DocumentRecord[], samples: readonly TemplateSample[]): Inventory {
  const usable = records.filter(({ setAside }) => setAside === undefined);
  const documents = new Map(usable.map((record) => [record.hash, record])).values().toArray();
  const templates = new Map(samples.map(({ template, record }) => [record, template]));
  const layouts = groupDocuments([...documents, ...templates.keys()])
    .map((members) => makeLayout(members, templates))
    .filter((layout) => layout.documents.length > 0)
    .toSorted((left, right) => right.documents.length - left.documents.length);
  return {
    layouts,
    setAside: records.filter(({ setAside }) => setAside !== undefined),
    copies: usable.length - documents.length,
  };
}

function makeLayout(group: LayoutGroup, templates: ReadonlyMap<DocumentRecord, string>): Layout {
  const members = group.flat();
  const first = members.find((member) => !templates.has(member));
  const template = members.map((member) => templates.get(member)).find((name) => name !== undefined);
  const wordings = group
    .map((wording) => newestFirst(wording.filter((member) => !templates.has(member))))
    .filter((wording) => wording.length > 0)
    .toSorted((left, right) => right.length - left.length);
  return {
    id: first?.hash.slice(0, 8) ?? '',
    ...(template !== undefined && { template }),
    documents: newestFirst(wordings.flat()),
    wordings,
  };
}

function newestFirst(documents: readonly DocumentRecord[]): DocumentRecord[] {
  return documents.toSorted((left, right) => monthOf(right).localeCompare(monthOf(left)));
}

/** The table of all layouts and the documents that are set aside, in Markdown. */
export function describeInventory({ layouts, setAside, copies }: Inventory): string {
  return [
    '# Layouts',
    '',
    `${String(layouts.length)} layouts, ${String(setAside.length)} documents set aside, ${String(copies)} copies.`,
    '',
    '| Layout | Files | Wordings | Newest | Looks like template | Made by |',
    '| --- | --- | --- | --- | --- | --- |',
    ...layouts.map(({ id, template = '', documents, wordings }) =>
      ['', id, documents.length, wordings.length, newestMonth(documents), template, producers(documents), ''].join(
        ' | ',
      ),
    ),
    '',
    '## Set aside',
    '',
    ...setAside.map(({ file, setAside: reason = '' }) => `- ${file}: ${reason}`),
    '',
  ].join('\n');
}

/** The files of a layout, and in how many of them each text of the first page occurs, for each wording. */
export function describeLayout({ id, template, wordings }: Layout): string {
  return [
    `# Layout ${id}`,
    '',
    template === undefined ? 'No template looks like it.' : `Looks like ${template}. Compare before you trust this.`,
    '',
    ...wordings.flatMap((documents, index) => describeWording(documents, index + 1)),
  ].join('\n');
}

function describeWording(documents: readonly DocumentRecord[], number: number): string[] {
  return [
    `## Wording ${String(number)}`,
    '',
    'Files, newest first:',
    '',
    ...documents.map(
      (document) =>
        `- ${monthOf(document) || 'no date'}, ${String(document.pageCount)} p., ${document.paper.join(' x ')}, ` +
        `${producerOf(document)}: ${document.file}`,
    ),
    '',
    'Texts of the first page in more than one file:',
    '',
    ...sharedTexts(documents).map(([text, count]) => `- ${String(count)}/${String(documents.length)} ${text}`),
    '',
  ];
}

/** Texts by the number of documents that have them. Texts that differ only in digits count as one. */
function sharedTexts(documents: readonly DocumentRecord[]): [string, number][] {
  const counts = new Map<string, { text: string; count: number }>();
  for (const { texts } of documents) {
    const labels = new Map(texts.filter(({ page }) => page === 1).map(({ text }) => [normalizeLabel(text), text]));
    for (const [label, text] of labels) {
      counts.set(label, { text, count: (counts.get(label)?.count ?? 0) + 1 });
    }
  }
  return Array.from(counts.values(), ({ text, count }): [string, number] => [text, count])
    .filter(([text, count]) => count > 1 && normalizeLabel(text) !== '')
    .toSorted(([, left], [, right]) => right - left);
}

function producers(documents: readonly DocumentRecord[]): string {
  return [...new Set(documents.map((document) => producerOf(document)))].slice(0, 3).join(', ').replaceAll('|', '/');
}

function producerOf({ metadata }: DocumentRecord): string {
  return metadata['Producer'] ?? metadata['Creator'] ?? 'unknown program';
}

function newestMonth([newest]: readonly DocumentRecord[]): string {
  return newest === undefined ? '' : monthOf(newest);
}

/** Year and month from a PDF date such as `D:20261227200546+01'00'`. */
function monthOf({ metadata }: DocumentRecord): string {
  const [, year, month] = /^D:(\d{4})(\d\d)/.exec(metadata['CreationDate'] ?? '') ?? [];
  return year === undefined || month === undefined ? '' : `${year}-${month}`;
}
