import { readFileSync } from 'node:fs';
import path from 'node:path';

import { expect, test } from './test';

const roboto = readFileSync(
  path.join(import.meta.dirname, '../../../libs/generator/shared/src/fonts/roboto/roboto-regular.woff2'),
  'base64',
);

test('opens a template by keyboard, with a visible focus that moves to the new heading', async ({ page }) => {
  await page.goto('./');
  const link = page.getByRole('link', { name: 'Wise Web / 0001' });
  await expect(link).toBeVisible();

  // After the name of the product, and the address and the button of the render server.
  for (let presses = 0; presses < 4; presses += 1) {
    await page.keyboard.press('Tab');
  }
  await expect(link).toBeFocused();
  await expect(link).toHaveCSS('outline-style', 'solid');
  await page.keyboard.press('Enter');

  await expect(page).toHaveURL(/#\/invoice\/wise-web\/0001$/);
  await expect(page.getByRole('heading', { level: 1, name: 'Wise Web invoice' })).toBeFocused();
});

test('downloads the code of a template only when it is opened', async ({ page }) => {
  const scripts: Promise<string>[] = [];
  page.on('response', (response) => {
    if (response.url().endsWith('.js')) {
      scripts.push(response.text());
    }
  });
  const hasTemplate = async (): Promise<boolean> => {
    const texts = await Promise.all(scripts);
    // A message of the model.
    return texts.some((script) => script.includes('Must not be larger than the subtotal'));
  };

  await page.goto('./');
  const link = page.getByRole('link', { name: 'Wise Web / 0001' });
  await expect(link).toBeVisible();
  await expect.poll(() => scripts.length).toBeGreaterThan(0);
  expect(await hasTemplate()).toBe(false);

  await link.click();
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Wise Web invoice');
  expect(await hasTemplate()).toBe(true);
});

test('downloads only the fonts of the opened template', async ({ page }) => {
  const scripts: Promise<string>[] = [];
  page.on('response', (response) => {
    if (response.url().endsWith('.js')) {
      scripts.push(response.text());
    }
  });
  const hasRoboto = async (): Promise<boolean> => {
    const texts = await Promise.all(scripts);
    return texts.some((script) => script.includes(roboto));
  };

  await page.goto('./#/invoice/wise-web/0001');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Wise Web invoice');
  expect(await hasRoboto()).toBe(false);

  await page.goto('./#/invoice/wise-classic/0001');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Wise Classic invoice');
  expect(await hasRoboto()).toBe(true);
});
