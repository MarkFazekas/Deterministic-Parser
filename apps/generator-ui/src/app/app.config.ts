import { type ApplicationConfig, provideBrowserGlobalErrorListeners } from '@angular/core';
import {
  provideRouter,
  RouteReuseStrategy,
  withComponentInputBinding,
  withHashLocation,
  withRouterConfig,
} from '@angular/router';

import { createRoutes } from './app.routes';
import { NewPageStrategy } from './new-page-strategy';
import { offeredTemplates, offerTemplates } from './offered-template';
import { templatePages } from './template-pages';

const templates = offerTemplates(templatePages);

/** Providers of the whole application. */
export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    { provide: offeredTemplates, useValue: templates },
    { provide: RouteReuseStrategy, useExisting: NewPageStrategy },
    provideRouter(
      createRoutes(templates),
      withComponentInputBinding(),
      // A static host has no file for a path of the router, but always serves the page before the `#`.
      withHashLocation(),
      // Otherwise, staying on a page after the Back button of the browser would lose a step of its history.
      withRouterConfig({ canceledNavigationResolution: 'computed' }),
    ),
  ],
};
