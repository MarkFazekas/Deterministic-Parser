import type { ParsedOriginal } from './parse-folder.ts';
import type { ParserAnswer } from './run-parser.ts';

const statuses = ['complete', 'incomplete', 'ambiguous', 'unknown_layout', 'no_readable_text', 'unreadable_file'];
const noLayout = 'none';

/** The layout of each file, by the inventory of its folder. */
export type LayoutsByFile = ReadonlyMap<string, string>;

/** The layout of an original; copies are listed in the inventory under one of their names only. */
export function layoutOf({ files }: Pick<ParsedOriginal, 'files'>, layouts: LayoutsByFile): string {
  return files.map((file) => layouts.get(file)).find((layout) => layout !== undefined) ?? noLayout;
}

/** How many originals have each status, by schema and reason. Shows nothing of an original. */
export function countStatuses(parsed: readonly ParsedOriginal[]): string {
  const groups = Map.groupBy(
    parsed,
    ({ answer }) => `${answer.status} | ${nameSchema(answer)} | ${nameReason(answer)}`,
  );
  return table(
    ['Status', 'Schema', 'Reason', 'Originals'],
    sortBySize(groups).map(([key, members]) => [key, members.length]),
  );
}

/** The statuses of each layout, and every original that is not complete, with its files. */
export function describeStatuses(parsed: readonly ParsedOriginal[], layouts: LayoutsByFile): string {
  const groups = Map.groupBy(parsed, (original) => layoutOf(original, layouts));
  const rows = sortBySize(groups).map(([layout, members]) => [
    layout,
    members.length,
    ...statuses.map((status) => members.filter(({ answer }) => answer.status === status).length),
  ]);
  const unfinished = parsed.filter(({ answer }) => answer.status !== 'complete');
  return [
    '# Statuses',
    '',
    countStatuses(parsed),
    '',
    '## By layout of the inventory',
    '',
    table(['Layout', 'Originals', ...statuses], rows),
    '',
    '## Not complete',
    '',
    table(
      ['Original', 'Layout', 'Status', 'Schema', 'Reason', 'Leftovers', 'Files'],
      unfinished.map((original) => [
        original.id,
        layoutOf(original, layouts),
        original.answer.status,
        nameSchema(original.answer),
        nameReason(original.answer),
        original.answer.leftovers?.length ?? 0,
        original.files.join(', ').replaceAll('|', '/'),
      ]),
    ),
    '',
  ].join('\n');
}

function nameSchema({ schema_version: schema }: ParserAnswer): string {
  return schema === null ? '' : `${schema.document_type}/${schema.name}/${schema.version}`;
}

/** Only the class of an error, such as `KeyError`, because its message can hold a text of the document. */
function nameReason({ reason, failure }: ParserAnswer): string {
  const problem =
    typeof failure === 'string' ? (/^\w+(?=:)/.exec(failure)?.[0] ?? 'does not fit the output model') : '';
  return reason ?? problem;
}

function sortBySize(groups: ReadonlyMap<string, readonly ParsedOriginal[]>): [string, readonly ParsedOriginal[]][] {
  return [...groups].toSorted(([, left], [, right]) => right.length - left.length);
}

function table(header: readonly string[], rows: readonly (readonly (string | number)[])[]): string {
  return [header, header.map(() => '---'), ...rows].map((cells) => `| ${cells.join(' | ')} |`).join('\n');
}
