import type { TemplatePages } from './offered-template';

/**
 * The page of each template version, by `document-type/name/version`, in the order of the picker. Import it dynamically:
 * the page brings the model of its template, which nobody else should download.
 */
export const templatePages: TemplatePages = {
  'invoice/wise-web/0001': async () => {
    const page = await import('@generator/invoice-wise-web-0001-page');
    return page.WiseWebPage;
  },
};
