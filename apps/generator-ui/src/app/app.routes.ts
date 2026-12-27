import type { Routes } from '@angular/router';

import type { OfferedTemplate } from './offered-template';
import { TemplatePicker } from './template-picker/template-picker';

const appTitle = 'Document Generator';

/** The picker, and one page per template that is loaded only when the user opens it. */
export function createRoutes(templates: readonly OfferedTemplate[]): Routes {
  return [
    { path: '', pathMatch: 'full', component: TemplatePicker, title: appTitle, data: { templates } },
    ...templates.map(({ path, documentType, name, loadPage }) => ({
      path,
      title: `${documentType} / ${name} - ${appTitle}`,
      loadComponent: async () => {
        const view = await import('./template-view/template-view');
        return view.TemplateView;
      },
      children: [{ path: '', loadComponent: loadPage }],
    })),
    { path: '**', redirectTo: '' },
  ];
}
