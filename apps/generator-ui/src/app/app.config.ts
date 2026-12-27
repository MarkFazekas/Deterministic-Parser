import { type ApplicationConfig, provideBrowserGlobalErrorListeners } from '@angular/core';
import { provideRouter, withComponentInputBinding, withHashLocation } from '@angular/router';
import { listTemplates } from '@generator/core';

import { createRoutes } from './app.routes';
import { offerTemplates } from './offered-template';
import { templatePages } from './template-pages';

const templates = offerTemplates(listTemplates(), templatePages);

/** Providers of the whole application. */
export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideRouter(
      createRoutes(templates),
      withComponentInputBinding(),
      // A static host has no file for a path of the router, but always serves the page before the `#`.
      withHashLocation(),
    ),
  ],
};
