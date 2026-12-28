import { test as base } from '@playwright/test';

import { blockForeignRequests, findStoredData } from './privacy';
import { type RunningService, startService } from './running-service';

/**
 * Playwright's `test`, which also fails when the page contacts anything but the site and the services of the test, stores
 * anything but the address of a service, or reports an error.
 */
export const test = base.extend<{
  cleanPage: undefined;
  ownUrls: string[];
  /** The real service. */
  service: RunningService;
  /** The service with prepared answers. */
  preparedService: RunningService;
}>({
  // The site, and after it the services.
  ownUrls: async ({ baseURL }, use) => {
    await use([String(baseURL)]);
  },
  service: async ({ baseURL, ownUrls }, use) => {
    const service = await startService('real', String(baseURL));
    ownUrls.push(service.address);
    await use(service);
    await service.stop();
  },
  preparedService: async ({ baseURL, ownUrls }, use) => {
    const service = await startService('prepared', String(baseURL));
    ownUrls.push(service.address);
    await use(service);
    await service.stop();
  },
  cleanPage: [
    async ({ context, ownUrls, page }, use) => {
      const errors: string[] = [];
      page.on('pageerror', ({ message }) => {
        errors.push(message);
      });
      page.on('console', (message) => {
        // A browser reports a server that refuses or does not answer as an error of the page.
        const isService = ownUrls.slice(1).some((address) => message.location().url.startsWith(`${address}/`));
        if (!isService && message.type() === 'error') {
          errors.push(message.text());
        }
      });
      const foreignRequests = await blockForeignRequests(context, ownUrls);

      await use(undefined);

      base.expect(foreignRequests, 'requests to another origin').toStrictEqual([]);
      const allowed = new Set(ownUrls.slice(1).map((address) => `local storage: parser-server = ${address}`));
      const stored = await findStoredData(page);
      const left = stored.filter((entry) => !allowed.has(entry));
      base.expect(left, 'data left in the browser').toStrictEqual([]);
      base.expect(errors, 'errors in the page').toStrictEqual([]);
    },
    { auto: true },
  ],
});

export { expect } from '@playwright/test';
