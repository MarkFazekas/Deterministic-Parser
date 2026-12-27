import type { Type } from '@angular/core';

/** Downloads the code of one template page. */
export type PageLoader = () => Promise<Type<unknown>>;

/** Page loaders by the name of the template version, such as `invoice/wise-web/0001`. */
export type TemplatePages = Readonly<Record<string, PageLoader>>;

/** A template version the user can open. */
export interface OfferedTemplate {
  readonly path: string;
  readonly label: string;
  readonly loadPage: PageLoader;
}

/** Names the template versions that have a page; one without a page works in the CLI only. */
export function offerTemplates(pages: TemplatePages): OfferedTemplate[] {
  return Object.entries(pages).map(([path, loadPage]) => ({ path, label: labelOf(path), loadPage }));
}

/** Names a template version for people, such as `Invoice / Wise Web / 0001`. */
function labelOf(path: string): string {
  return path
    .split('/')
    .map((slug) => toTitle(slug))
    .join(' / ');
}

/** Turns `wise-web` into `Wise Web`. */
function toTitle(slug: string): string {
  return slug.replaceAll(/(?:^|-)[a-z]/g, (start) => start.replace('-', ' ').toUpperCase());
}
