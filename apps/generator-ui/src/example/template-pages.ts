import type { TemplatePages } from '../app/offered-template';

/** Replaces the real pages in the `example` build, which only the browser tests use. */
export const templatePages: TemplatePages = {
  'invoice/wise-web/0001': async () => {
    const page = await import('./example-page');
    return page.ExamplePage;
  },
};
