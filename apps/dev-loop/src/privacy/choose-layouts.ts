import type { DocumentRecord } from '../inventory/document-record.ts';
import { readLayout, recallLayouts, rememberLayouts, splitLayouts } from './branch-layout.ts';
import { noteLayoutsOf, readNotedLayouts } from './template-layouts.ts';

/** The originals of one layout, and why they are compared. */
export interface ChosenLayout {
  /** The template, or the schema without one. Missing for a layout that was named for a branch that touches neither. */
  readonly owner?: string;
  readonly id: string;
  readonly documents: readonly DocumentRecord[];
}

/** What the amounts and dates of a push are compared with. */
export interface Choice {
  readonly layouts: readonly ChosenLayout[];
  /** Templates and schemas for which somebody said that no original exists. */
  readonly withoutOriginals: readonly string[];
  /** Templates and schemas whose layouts nobody has named yet. */
  readonly unknown: readonly string[];
}

/** What a push touches, such as `invoice/acme/0001`. */
export interface Touched {
  readonly templates: readonly string[];
  /** Only those without a template of the same name. */
  readonly schemas: readonly string[];
}

/** Where the originals and the notes about them are. */
export interface Places {
  readonly workspace: string;
  readonly devLoopFolder: string;
  readonly originals: readonly DocumentRecord[];
}

/**
 * Notes the given layouts, each written `<id>`, `none` or `<owner>=<id>`, and returns those of the owners, which are the
 * touched templates and the touched schemas without one, and of the branch.
 */
export function chooseLayouts(places: Places, touched: Touched, given: readonly string[]): Choice {
  for (const text of given) {
    noteLayouts(places, touched, text);
  }
  const { workspace, devLoopFolder, originals } = places;
  const owners = [...touched.templates, ...touched.schemas];
  const noted = readNotedLayouts(devLoopFolder, touched.schemas);
  const read = (id: string): Omit<ChosenLayout, 'owner'> => ({
    id,
    documents: readLayout(devLoopFolder, id, originals),
  });
  return {
    layouts: [
      ...owners.flatMap((owner) => (noted.get(owner) ?? []).map((id) => ({ owner, ...read(id) }))),
      ...recallLayouts(workspace).map((id) => read(id)),
    ],
    withoutOriginals: owners.filter((owner) => noted.get(owner)?.length === 0),
    unknown: owners.filter((owner) => !noted.has(owner)),
  };
}

function noteLayouts({ workspace, devLoopFolder, originals }: Places, touched: Touched, text: string): void {
  const { ids, owner } = readGiven(text, [...touched.templates, ...touched.schemas]);
  const layouts = splitLayouts(ids);
  // A wrong name fails here and is not noted.
  for (const layout of layouts) {
    readLayout(devLoopFolder, layout, originals);
  }
  if (owner === undefined) {
    rememberLayouts(workspace, layouts);
  } else {
    noteLayoutsOf(devLoopFolder, { id: owner, isSchema: touched.schemas.includes(owner) }, layouts);
  }
}

/** Splits `<owner>=<id>`, and refuses what would be noted for the wrong one or without a decision. */
function readGiven(text: string, owners: readonly string[]): { ids: string; owner: string | undefined } {
  const [ids = '', named] = text.split('=').toReversed();
  // An unset variable of a shell must not say that there are no originals.
  if (ids.split(',').some((id) => id.trim() === '')) {
    throw new Error(`--layout "${text}" has no id. Write one from layouts.md of the batch, or none.`);
  }
  if (named === undefined && owners.length > 1) {
    throw new Error(
      `This branch touches several templates or schemas. Name one: --layout ${owners.join('=<id> --layout ')}=<id>`,
    );
  }
  if (named !== undefined && !owners.includes(named)) {
    throw new Error(`This branch does not touch ${named}, only: ${owners.join(', ')}`);
  }
  return { ids, owner: named ?? owners[0] };
}
