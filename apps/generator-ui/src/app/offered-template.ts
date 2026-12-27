import type { Type } from '@angular/core';
import type { TemplateId } from '@generator/core';

/** Downloads the code of one template page. */
export type PageLoader = () => Promise<Type<unknown>>;

/** Page loaders by the path of the template version, such as `invoice/wise-web/0001`. */
export type TemplatePages = Readonly<Partial<Record<string, PageLoader>>>;

/** A template version the user can open. */
export interface OfferedTemplate {
  readonly path: string;
  readonly label: string;
  readonly loadPage: PageLoader;
}

/** Keeps the registered templates that have a page; one without a page works in the CLI only. */
export function offerTemplates(templates: readonly TemplateId[], pages: TemplatePages): OfferedTemplate[] {
  const offered: OfferedTemplate[] = [];
  for (const { documentType, name, version } of templates) {
    const path = `${documentType}/${name}/${version}`;
    const loadPage = pages[path];
    if (loadPage) {
      offered.push({ path, label: `${toTitle(documentType)} / ${toTitle(name)} / ${version}`, loadPage });
    }
  }
  return offered;
}

/** Turns `wise-web` into `Wise Web`. */
function toTitle(slug: string): string {
  return slug.replaceAll(/(?:^|-)[a-z]/g, (start) => start.replace('-', ' ').toUpperCase());
}
