import { AxeBuilder } from '@axe-core/playwright';

import { expect, test } from '../test';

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
  await expect(page.getByRole('heading', { level: 1, name: 'Example form' })).toBeFocused();
});

test('has no accessibility violation in the list of templates', async ({ page }) => {
  await page.goto('./');
  await expect(page.getByRole('navigation', { name: 'Templates' })).toBeVisible();

  const { violations } = await new AxeBuilder({ page }).analyze();

  expect(violations).toStrictEqual([]);
});
