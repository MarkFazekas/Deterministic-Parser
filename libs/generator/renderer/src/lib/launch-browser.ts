import { type Browser, chromium } from 'playwright-core';

/**
 * Starts a browser without a window that cannot reach any network address, this machine included. The offline mode of a
 * page is not enough: the browser does not wait until it takes effect, so the first requests of a document can be faster.
 */
export function launchBrowser(timeLimit: number): Promise<Browser> {
  return chromium.launch({
    args: [
      // Hinting depends on the machine, moves the letters and so changes the line breaks.
      '--font-render-hinting=none',
      // Fails every host before a connection, also `localhost` and addresses in numbers.
      '--host-resolver-rules=MAP * ^NOTFOUND',
    ],
    timeout: timeLimit,
  });
}
