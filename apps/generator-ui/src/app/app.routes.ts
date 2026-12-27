import type { Routes } from '@angular/router';

import type { OfferedTemplate } from './offered-template';
import { TemplatePicker } from './template-picker/template-picker';
import type { TemplateView } from './template-view/template-view';

const appTitle = 'Document Generator';

/** The picker, and one page per template that is loaded only when the user opens it. */
export function createRoutes(templates: readonly OfferedTemplate[]): Routes {
  return [
    { path: '', pathMatch: 'full', component: TemplatePicker, title: appTitle, data: { templates } },
    ...templates.map(({ path, documentType, name, loadForm }) => ({
      path,
      title: `${documentType} / ${name} - ${appTitle}`,
      loadComponent: async () => {
        const view = await import('./template-view/template-view');
        return view.TemplateView;
      },
      resolve: { form: loadForm },
      canDeactivate: [(view: TemplateView) => view.confirmLeaving()],
      // Loading a file opens the same address again, with a new page (see `NewPageStrategy`).
      runGuardsAndResolvers: 'always' as const,
      children: [
        {
          path: '',
          loadComponent: async () => {
            const form = await loadForm();
            return form.page;
          },
        },
      ],
    })),
    { path: '**', redirectTo: '' },
  ];
}
