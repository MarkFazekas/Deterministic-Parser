import { spawn } from 'node:child_process';
import { once } from 'node:events';

import { test as base } from '@playwright/test';

import { blockForeignRequests, findStoredData } from './privacy';
import { program } from './run-cli';

/** A running render server. */
interface TestServer {
  readonly address: string;
  /** Ends the server, as if the user had closed its window. */
  readonly stop: () => Promise<void>;
}

/**
 * Playwright's `test`, which also fails when the page contacts another origin, stores anything or reports an error. A
 * test that asks for `renderServer` gets one, and its page may contact exactly this server and store its address.
 */
export const test = base.extend<{ cleanPage: undefined; ownUrls: string[]; renderServer: TestServer }>({
  // The site, and after it the render server.
  ownUrls: async ({ baseURL }, use) => {
    await use([String(baseURL)]);
  },
  renderServer: async ({ baseURL, ownUrls }, use) => {
    const server = spawn(process.execPath, [program, 'serve', '--port', '0', '--origin', String(baseURL)], {
      stdio: ['ignore', 'pipe', 'inherit'],
    });
    const [output] = (await once(server.stdout, 'data')) as [Buffer];
    const address = /http:\S+/.exec(output.toString())?.[0] ?? '';
    const stop = async (): Promise<void> => {
      if (server.exitCode !== null || server.signalCode !== null) {
        return;
      }
      server.kill('SIGTERM');
      await once(server, 'exit');
    };
    ownUrls.push(address);
    await use({ address, stop });
    await stop();
  },
  cleanPage: [
    async ({ context, ownUrls, page }, use) => {
      const errors: string[] = [];
      page.on('pageerror', ({ message }) => {
        errors.push(message);
      });
      page.on('console', (message) => {
        // A browser reports a server that does not answer as an error of the page.
        const isServer = ownUrls.slice(1).some((address) => message.location().url.startsWith(`${address}/`));
        if (!isServer && message.type() === 'error') {
          errors.push(message.text());
        }
      });
      const foreignRequests = await blockForeignRequests(context, ownUrls);

      await use(undefined);

      base.expect(foreignRequests, 'requests to another origin').toStrictEqual([]);
      const stored = await findStoredData(page);
      const allowed = ownUrls.length > 1 ? 'local storage: render-server' : undefined;
      const left = stored.filter((entry) => entry !== allowed);
      base.expect(left, 'data left in the browser').toStrictEqual([]);
      base.expect(errors, 'errors in the page').toStrictEqual([]);
    },
    { auto: true },
  ],
});

export { expect } from '@playwright/test';
