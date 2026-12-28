import type { TemplatePages } from './offered-template';

/**
 * The form of each template version, by `document-type/name/version`, in the order of the picker. Import it dynamically:
 * the form brings the model of its template, which nobody else should download.
 */
export const templatePages: TemplatePages = {
  'invoice/wise-web/0001': async () => {
    const library = await import('@generator/invoice-wise-web-0001-page');
    return library.wiseWebForm;
  },
  'invoice/wise-classic/0001': async () => {
    const library = await import('@generator/invoice-wise-classic-0001-page');
    return library.wiseClassicForm;
  },
};
