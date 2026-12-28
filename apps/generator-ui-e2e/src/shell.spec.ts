import { AxeBuilder } from '@axe-core/playwright';

import { expect, test } from './test';

test.beforeEach(async ({ page }) => {
  await page.goto('./');
});

test('shows the templates and the disclaimer', async ({ page }) => {
  await expect(page).toHaveTitle('Document Generator');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Choose a template');
  const templates = page.getByRole('navigation', { name: 'Templates' });
  await expect(templates.getByRole('heading', { level: 2 })).toHaveText(['Invoice']);
  await expect(templates.getByRole('link')).toHaveText([
    'Wise Web / 0001',
    'Wise Classic / 0001',
    'Stripe / 0001',
    'Elopage / 0001',
    'Digistore24 / 0001',
  ]);
  await expect(page.locator('footer')).toHaveText('Not certified invoicing software.');
});

for (const colorScheme of ['light', 'dark'] as const) {
  test(`has no accessibility violation in the ${colorScheme} colours`, async ({ page }) => {
    await page.emulateMedia({ colorScheme });
    await expect(page.getByRole('navigation', { name: 'Templates' })).toBeVisible();

    const { violations } = await new AxeBuilder({ page }).analyze();

    expect(violations).toStrictEqual([]);
  });
}

test('opens the start page by keyboard, with a visible focus', async ({ page }) => {
  await page.goto('./#/unknown');
  const home = page.getByRole('link', { name: 'Document Generator' });

  await page.keyboard.press('Tab');
  await expect(home).toBeFocused();
  await expect(home).toHaveCSS('outline-style', 'solid');
  await page.keyboard.press('Enter');

  await expect(page).toHaveURL(/#\/$/);
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
});

test('fits a narrow phone without sideways scrolling', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 568 });

  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

  expect(overflow).toBeLessThanOrEqual(0);
});
