import { InjectionToken, type Type } from '@angular/core';
import type { FieldLabels, Template, TemplatePage } from '@generator/shared';

/** What the shell gets from the page library of a template. */
export interface TemplateForm {
  readonly page: Type<TemplatePage>;
  readonly template: Template;
  readonly labels: FieldLabels;
}

/** Downloads the form of one template. */
export type FormLoader = () => Promise<TemplateForm>;

/** Form loaders by the name of the template version, such as `invoice/wise-web/0001`. */
export type TemplatePages = Readonly<Record<string, FormLoader>>;

/** A template version the user can open. */
export interface OfferedTemplate {
  readonly path: string;
  /** The document type for people, such as `Bank Statement`. */
  readonly documentType: string;
  /** Name and version for people, such as `Wise Web / 0001`. */
  readonly name: string;
  readonly loadForm: FormLoader;
}

/** Every template version the user can open, in the order of the picker. */
export const offeredTemplates = new InjectionToken<readonly OfferedTemplate[]>('offered templates');

/** Names the template versions that have a page; one without a page works in the CLI only. */
export function offerTemplates(pages: TemplatePages): OfferedTemplate[] {
  return Object.entries(pages).map(([path, loadForm]) => {
    const [documentType = '', ...name] = path.split('/').map((slug) => toTitle(slug));
    return { path, documentType, name: name.join(' / '), loadForm };
  });
}

/** Turns `wise-web` into `Wise Web`. */
function toTitle(slug: string): string {
  return slug.replaceAll(/(?:^|-)[a-z]/g, (start) => start.replace('-', ' ').toUpperCase());
}
