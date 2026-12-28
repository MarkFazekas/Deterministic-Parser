import { type ApplicationConfig, provideBrowserGlobalErrorListeners } from '@angular/core';

/** Providers of the whole application. */
export const appConfig: ApplicationConfig = {
  providers: [provideBrowserGlobalErrorListeners()],
};
