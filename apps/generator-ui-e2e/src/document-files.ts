import { readFileSync } from 'node:fs';

import type { Locator, Page } from '@playwright/test';

/** Chooses a file for loading: its path, or a name and a text. */
export async function loadFile(
  page: Page,
  file: string | { readonly name: string; readonly text: string },
): Promise<void> {
  await page
    .getByLabel('File to load')
    .setInputFiles(
      typeof file === 'string'
        ? file
        : { name: file.name, mimeType: 'application/json', buffer: Buffer.from(file.text) },
    );
}

/** Saves the open form and returns the downloaded file. */
export async function saveFile(
  page: Page,
): Promise<{ readonly name: string; readonly path: string; readonly text: string }> {
  const started = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Save to a file' }).press('Enter');
  const download = await started;
  const path = await download.path();
  return { name: download.suggestedFilename(), path, text: readFileSync(path, 'utf8') };
}

/** The question before unsaved changes are lost. */
export function leaveDialog(page: Page): Locator {
  return page.getByRole('alertdialog', { name: 'Discard your changes?' });
}
