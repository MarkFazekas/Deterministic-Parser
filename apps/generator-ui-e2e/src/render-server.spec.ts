import { readFileSync } from 'node:fs';

import { AxeBuilder } from '@axe-core/playwright';
import type { Page } from '@playwright/test';

import { loadFile } from './document-files';
import { runCli } from './run-cli';
import { listSamples } from './samples';
import { expect, test } from './test';

const sample = listSamples('invoice/wise-web/0001').find((file) => file.includes('every-field-logo')) ?? '';
const downloadButton = { name: 'Download the PDF' };
const printButton = { name: 'Print or save as PDF' };

test.use({ contextOptions: { reducedMotion: 'reduce' } });

/** Enters the address of a server on the start page, with the keyboard. */
async function connect(page: Page, address: string): Promise<void> {
  await page.goto('./');
  await page.getByLabel('Address of a render server').fill(address);
  await page.keyboard.press('Enter');
}

/** What the browser keeps, with the values. */
function readStorage(page: Page): Promise<Record<string, unknown>> {
  return page.evaluate(() => Object.fromEntries(Object.entries(localStorage)));
}

/** Reads a PDF without the time at which it was made. */
function readPdf(file: string): string {
  return readFileSync(file, 'latin1').replaceAll(/\/(?:CreationDate|ModDate) \(.*?\)/g, '');
}

test('downloads the PDF of the CLI with one click', async ({ page, renderServer }, testInfo) => {
  await connect(page, renderServer.address);
  await expect(page.getByRole('status')).toHaveText(/^Connected\./);
  expect(await readStorage(page)).toStrictEqual({ 'render-server': renderServer.address });

  await loadFile(page, sample);
  const started = page.waitForEvent('download');
  await page.getByRole('button', downloadButton).press('Enter');
  const download = await started;

  expect(download.suggestedFilename()).toMatch(/^Invoice .+\.pdf$/);
  await expect(page.getByText(`Saved as “${download.suggestedFilename()}”`)).toBeVisible();
  const pdf = testInfo.outputPath('cli.pdf');
  // The server uses an installed original font too.
  runCli('render', sample, pdf, '--original-fonts');
  expect(readPdf(await download.path()) === readPdf(pdf), 'both PDFs are equal').toBe(true);
  await expect(page.getByRole('button', printButton)).toBeVisible();
});

test('checks the address again after a reload, until the user removes it', async ({ page, renderServer }) => {
  await connect(page, renderServer.address);
  await expect(page.getByRole('status')).toHaveText(/^Connected\./);

  await page.reload();
  await expect(page.getByLabel('Address of a render server')).toHaveValue(renderServer.address);
  await expect(page.getByRole('status')).toHaveText(/^Connected\./);

  await page.getByRole('button', { name: 'Remove' }).click();
  await expect(page.getByRole('status')).toBeEmpty();
  expect(await readStorage(page)).toStrictEqual({});
  const requests: string[] = [];
  page.on('request', (request) => {
    requests.push(request.url());
  });
  await page.reload();
  await page.getByRole('link', { name: 'Wise Web / 0001' }).click();
  await expect(page.getByRole('button', printButton)).toBeVisible();
  await expect(page.getByRole('button', downloadButton)).toBeHidden();
  expect(requests.filter((url) => url.startsWith(renderServer.address))).toStrictEqual([]);
});

test('says that a stopped server cannot be reached, and finds it again', async ({ baseURL, page, renderServer }) => {
  await renderServer.stop();
  await connect(page, renderServer.address);
  await expect(page.getByRole('status')).toHaveText(/cannot be reached.+Printing still works\.$/);
  const { violations } = await new AxeBuilder({ page }).analyze();
  expect(violations).toStrictEqual([]);

  await page.getByRole('link', { name: 'Wise Web / 0001' }).click();
  const checkButton = page.getByRole('button', { name: 'Check the server again' });
  await expect(checkButton).toBeVisible();
  await expect(page.getByRole('button', downloadButton)).toBeHidden();
  await expect(page.getByRole('button', printButton)).toBeVisible();

  // Stands in for a server that the user has started again.
  await page.route(`${renderServer.address}/`, (route) =>
    route.fulfill({
      headers: { 'Access-Control-Allow-Origin': new URL(String(baseURL)).origin },
      json: { service: 'generator-render-server' },
    }),
  );
  await checkButton.press('Enter');
  await expect(page.getByRole('button', downloadButton)).toBeVisible();
  await expect(checkButton).toBeHidden();
  await expect(page.getByRole('button', printButton)).toBeFocused();
});

test('keeps the form when the server disappears', async ({ page, renderServer }) => {
  await connect(page, renderServer.address);
  await expect(page.getByRole('status')).toHaveText(/^Connected\./);
  await page.getByRole('link', { name: 'Wise Web / 0001' }).click();
  await page.getByLabel('Invoice number').fill('INV-1');
  await expect(page.getByRole('button', downloadButton)).toBeVisible();

  await renderServer.stop();
  await page.getByRole('button', downloadButton).press('Enter');

  const panel = page.getByRole('region', { name: 'Make the PDF' });
  await expect(panel.getByRole('alert')).toHaveText(
    'No PDF was made. The render server did not answer. Your form is unchanged.',
  );
  await expect(page.getByRole('button', downloadButton)).toBeHidden();
  await expect(page.getByLabel('Invoice number')).toHaveValue('INV-1');
  await expect(page.getByRole('button', printButton)).toBeFocused();
  const { violations } = await new AxeBuilder({ page }).analyze();
  expect(violations).toStrictEqual([]);
});

test('says that the server could not make the PDF, and offers it again', async ({ baseURL, page, renderServer }) => {
  await page.route(`${renderServer.address}/pdf`, (route) =>
    route.fulfill({
      status: 500,
      headers: { 'Access-Control-Allow-Origin': new URL(String(baseURL)).origin },
      json: { problems: [{ path: [], message: 'The PDF could not be made' }] },
    }),
  );
  await connect(page, renderServer.address);
  await loadFile(page, sample);
  await page.getByRole('button', downloadButton).click();

  await expect(
    page.getByRole('alert').filter({ hasText: 'No PDF was made. The PDF could not be made.' }),
  ).toBeVisible();
  await expect(page.getByRole('button', downloadButton)).toBeVisible();
});

test('fits a narrow phone with a server', async ({ page, renderServer }) => {
  await page.setViewportSize({ width: 320, height: 568 });
  await connect(page, renderServer.address);
  await expect(page.getByRole('status')).toHaveText(/^Connected\./);
  const overflow = (): Promise<number> => page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  expect(await overflow()).toBeLessThanOrEqual(0);

  await page.getByRole('link', { name: 'Wise Web / 0001' }).click();
  await expect(page.getByRole('button', downloadButton)).toBeVisible();
  expect(await overflow()).toBeLessThanOrEqual(0);
});
