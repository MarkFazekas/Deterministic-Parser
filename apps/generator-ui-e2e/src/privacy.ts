import type { BrowserContext, Page } from '@playwright/test';

/**
 * Blocks every request and WebSocket to another origin than the given ones, and returns the list that collects their
 * addresses. An address added to the given list later counts too.
 */
export async function blockForeignRequests(
  context: BrowserContext,
  ownUrls: readonly string[],
): Promise<readonly string[]> {
  const blocked: string[] = [];
  const isForeign = ({ protocol, host }: URL): boolean =>
    /^(?:http|ws)s?:$/.test(protocol) && ownUrls.every((url) => new URL(url).host !== host);
  await context.route(isForeign, (route) => {
    blocked.push(route.request().url());
    return route.abort();
  });
  await context.routeWebSocket(isForeign, (socket) => {
    blocked.push(socket.url());
    return socket.close();
  });
  return blocked;
}

/**
 * Names everything the page has left in the browser.
 *
 * What a worker does on its own and a beacon sent while the page closes are not covered.
 */
export async function findStoredData(page: Page): Promise<string[]> {
  const cookies = await page.context().cookies();
  const stored = await page.evaluate(async () => {
    const databases = await indexedDB.databases();
    const caches = await globalThis.caches.keys();
    const workers = await navigator.serviceWorker.getRegistrations();
    const directory = await navigator.storage.getDirectory();
    const files = await Array.fromAsync(directory.keys());
    return [
      ...Object.keys(localStorage).map((key) => `local storage: ${key}`),
      ...Object.keys(sessionStorage).map((key) => `session storage: ${key}`),
      ...databases.map(({ name = '' }) => `IndexedDB: ${name}`),
      ...caches.map((name) => `cache: ${name}`),
      ...files.map((name) => `private file: ${name}`),
      ...workers.map(({ scope }) => `service worker: ${scope}`),
    ];
  });
  return [...cookies.map(({ name }) => `cookie: ${name}`), ...stored];
}
