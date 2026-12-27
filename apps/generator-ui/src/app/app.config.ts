import { type ApplicationConfig, provideBrowserGlobalErrorListeners } from '@angular/core';
import { provideRouter, withComponentInputBinding, withHashLocation } from '@angular/router';

import { createRoutes } from './app.routes';
import { offerTemplates } from './offered-template';
import { templatePages } from './template-pages';

/** Providers of the whole application. */
export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideRouter(
      createRoutes(offerTemplates(templatePages)),
      withComponentInputBinding(),
      // A static host has no file for a path of the router, but always serves the page before the `#`.
      withHashLocation(),
    ),
  ],
};
