import { readFile } from 'node:fs/promises';

import type { Locator, Page, Request } from '@playwright/test';

/** The field for the address of the server. */
export function addressField(page: Page): Locator {
  return page.getByLabel('Address of your parser server');
}

/** What the page says about the server. */
export function serverStatus(page: Page): Locator {
  return page.getByRole('region', { name: 'Your server' }).getByRole('status');
}

/** Opens the page and enters the address of a server with the keyboard. */
export async function connect(page: Page, address: string): Promise<void> {
  await page.goto('./');
  await addressField(page).fill(address);
  await page.keyboard.press('Enter');
}

/** Chooses a file in the file dialog, which the keyboard opens. */
export async function choosePdf(page: Page, name: string, body: Buffer | string): Promise<void> {
  const opened = page.waitForEvent('filechooser');
  await page.getByRole('button', { name: 'Choose a PDF' }).press('Enter');
  const dialog = await opened;
  await dialog.setFiles({ name, mimeType: 'application/pdf', buffer: Buffer.from(body) });
}

/** Drops files somewhere on the page. */
export async function dropFiles(page: Page, target: Locator, ...names: readonly string[]): Promise<void> {
  const transfer = await page.evaluateHandle((fileNames) => {
    const dropped = new DataTransfer();
    for (const fileName of fileNames) {
      dropped.items.add(new File(['no PDF'], fileName, { type: 'application/pdf' }));
    }
    return dropped;
  }, names);
  await target.dispatchEvent('dragover', { dataTransfer: transfer });
  await target.dispatchEvent('drop', { dataTransfer: transfer });
}

/** Holds back the requests of one method to a service, like a busy one would, until the test lets them go on. */
export async function holdRequests(
  page: Page,
  address: string,
  method: 'GET' | 'POST',
): Promise<{ readonly arrived: Promise<Request>; readonly release: () => void }> {
  const gate = Promise.withResolvers<undefined>();
  const isHeld = (request: Request): boolean => request.method() === method && request.url().startsWith(`${address}/`);
  await page.route(`${address}/**`, async (route) => {
    if (isHeld(route.request())) {
      await gate.promise;
    }
    await route.fallback();
  });
  return {
    arrived: page.waitForRequest(isHeld),
    release: () => {
      gate.resolve(undefined);
    },
  };
}

/** What the page says about the PDF. */
export function outcome(page: Page): Locator {
  return page.getByRole('region', { name: 'Your PDF' }).getByRole('status');
}

/** Downloads the JSON with the keyboard. */
export async function downloadJson(page: Page): Promise<{ readonly name: string; readonly text: string }> {
  const started = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Download the JSON' }).press('Enter');
  const download = await started;
  return { name: download.suggestedFilename(), text: await readFile(await download.path(), 'utf8') };
}
