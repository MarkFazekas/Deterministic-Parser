import type { Type } from '@angular/core';
import type { TemplatePage } from '@generator/shared';

/** Downloads the code of one template page. */
export type PageLoader = () => Promise<Type<TemplatePage>>;

/** Page loaders by the name of the template version, such as `invoice/wise-web/0001`. */
export type TemplatePages = Readonly<Record<string, PageLoader>>;

/** A template version the user can open. */
export interface OfferedTemplate {
  readonly path: string;
  /** The document type for people, such as `Bank Statement`. */
  readonly documentType: string;
  /** Name and version for people, such as `Wise Web / 0001`. */
  readonly name: string;
  readonly loadPage: PageLoader;
}

/** Names the template versions that have a page; one without a page works in the CLI only. */
export function offerTemplates(pages: TemplatePages): OfferedTemplate[] {
  return Object.entries(pages).map(([path, loadPage]) => {
    const [documentType = '', ...name] = path.split('/').map((slug) => toTitle(slug));
    return { path, documentType, name: name.join(' / '), loadPage };
  });
}

/** Turns `wise-web` into `Wise Web`. */
function toTitle(slug: string): string {
  return slug.replaceAll(/(?:^|-)[a-z]/g, (start) => start.replace('-', ' ').toUpperCase());
}
