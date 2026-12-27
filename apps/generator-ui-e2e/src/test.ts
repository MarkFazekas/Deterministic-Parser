import { test as base } from '@playwright/test';

import { blockForeignRequests, findStoredData } from './privacy';

/** Playwright's `test`, which also fails when the page contacts another origin, stores anything or reports an error. */
export const test = base.extend<{ cleanPage: undefined }>({
  cleanPage: [
    async ({ baseURL, context, page }, use) => {
      const errors: string[] = [];
      page.on('pageerror', ({ message }) => {
        errors.push(message);
      });
      page.on('console', (message) => {
        if (message.type() === 'error') {
          errors.push(message.text());
        }
      });
      const foreignRequests = await blockForeignRequests(context, baseURL);

      await use(undefined);

      base.expect(foreignRequests, 'requests to another origin').toStrictEqual([]);
      base.expect(await findStoredData(page), 'data left in the browser').toStrictEqual([]);
      base.expect(errors, 'errors in the page').toStrictEqual([]);
    },
    { auto: true },
  ],
});

export { expect } from '@playwright/test';
