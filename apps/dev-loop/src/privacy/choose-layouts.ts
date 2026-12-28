import type { DocumentRecord } from '../inventory/document-record.ts';
import { readLayout, recallLayouts, rememberLayouts, splitLayouts } from './branch-layout.ts';
import { noteTemplateLayouts, readTemplateLayouts } from './template-layouts.ts';

/** The originals of one layout, and why they are compared. */
export interface ChosenLayout {
  /** Missing for a layout that was named for a branch without a template. */
  readonly template?: string;
  readonly id: string;
  readonly documents: readonly DocumentRecord[];
}

/** What the amounts and dates of a push are compared with. */
export interface Choice {
  readonly layouts: readonly ChosenLayout[];
  /** Templates for which somebody said that no original exists. */
  readonly withoutOriginals: readonly string[];
  /** Templates whose layouts nobody has named yet. */
  readonly unknown: readonly string[];
}

/** Where the originals and the notes about them are. */
export interface Places {
  readonly workspace: string;
  readonly devLoopFolder: string;
  readonly originals: readonly DocumentRecord[];
}

/**
 * Notes the given layouts, each written `<id>`, `none` or `<template>=<id>`, and returns those of the touched templates
 * and of the branch.
 */
export function chooseLayouts(places: Places, templates: readonly string[], given: readonly string[]): Choice {
  for (const text of given) {
    noteLayouts(places, templates, text);
  }
  const { workspace, devLoopFolder, originals } = places;
  const noted = new Map(Object.entries(readTemplateLayouts(devLoopFolder)));
  const read = (id: string): Omit<ChosenLayout, 'template'> => ({
    id,
    documents: readLayout(devLoopFolder, id, originals),
  });
  return {
    layouts: [
      ...templates.flatMap((template) => (noted.get(template) ?? []).map((id) => ({ template, ...read(id) }))),
      ...recallLayouts(workspace).map((id) => read(id)),
    ],
    withoutOriginals: templates.filter((template) => noted.get(template)?.length === 0),
    unknown: templates.filter((template) => !noted.has(template)),
  };
}

function noteLayouts(
  { workspace, devLoopFolder, originals }: Places,
  templates: readonly string[],
  text: string,
): void {
  const [ids = '', named] = text.split('=').toReversed();
  if (named === undefined && templates.length > 1) {
    throw new Error(
      `This branch touches several templates. Name one: --layout ${templates.join('=<id> --layout ')}=<id>`,
    );
  }
  const layouts = splitLayouts(ids);
  // A wrong name fails here and is not noted.
  for (const layout of layouts) {
    readLayout(devLoopFolder, layout, originals);
  }
  const template = named ?? templates[0];
  if (template === undefined) {
    rememberLayouts(workspace, layouts);
  } else {
    noteTemplateLayouts(devLoopFolder, template, layouts);
  }
}
