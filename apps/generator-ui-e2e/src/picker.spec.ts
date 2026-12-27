import { expect, test } from './test';

test('opens a template by keyboard, with a visible focus that moves to the new heading', async ({ page }) => {
  await page.goto('./');
  const link = page.getByRole('link', { name: 'Invoice / Wise Web / 0001' });
  await expect(link).toBeVisible();

  await page.keyboard.press('Tab');
  await page.keyboard.press('Tab');
  await expect(link).toBeFocused();
  await expect(link).toHaveCSS('outline-style', 'solid');
  await page.keyboard.press('Enter');

  await expect(page).toHaveURL(/#\/invoice\/wise-web\/0001$/);
  await expect(page.getByRole('heading', { level: 1, name: 'Wise Web invoice' })).toBeFocused();
});

test('downloads the code of a template only when it is opened', async ({ page }) => {
  const scripts: string[] = [];
  page.on('response', async (response) => {
    if (response.url().endsWith('.js')) {
      scripts.push(await response.text());
    }
  });
  // A message of the model.
  const hasTemplate = (): boolean => scripts.some((script) => script.includes('Must not be larger than the subtotal'));

  await page.goto('./');
  const link = page.getByRole('link', { name: 'Invoice / Wise Web / 0001' });
  await expect(link).toBeVisible();
  await expect.poll(() => scripts.length).toBeGreaterThan(0);
  expect(hasTemplate()).toBe(false);

  await link.click();
  await expect.poll(hasTemplate).toBe(true);
});
