import { AxeBuilder } from '@axe-core/playwright';

import { chooseCurrency, item, total } from '../form-parts';
import { expect, test } from '../test';

// What only this page has. The tests of Wise Web cover the shared fields and the shell.

// Without animations, which would leave colours and positions half way.
test.use({ timezoneId: 'Pacific/Auckland', contextOptions: { reducedMotion: 'reduce' } });

test.beforeEach(async ({ page }) => {
  // Still the day before in UTC.
  await page.clock.setFixedTime(new Date('2027-03-09T09:00:00+13:00'));
  await page.goto('./#/invoice/thrivecart/0001');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('ThriveCart invoice');
});

test('starts with today and one item', async ({ page }) => {
  await expect(page.getByLabel('Date', { exact: true })).toHaveValue('2027-03-09');
  await expect(page.getByLabel('Date', { exact: true })).toHaveAccessibleDescription(/Prints as March 9th 2027/);
  await expect(item(page, 1).getByLabel('Description')).toHaveValue('');
});

test('calculates as the invoice prints it, without the later payments', async ({ page }) => {
  await item(page, 1).getByLabel('Price').fill('64');
  await item(page, 1).getByLabel('Amount of each').fill('18.50');
  await expect(page.getByRole('definition')).toHaveCount(1);
  await page.getByLabel('Tax rate').fill('20');

  await expect(total(page, 'Subtotal')).toHaveText('$64.00');
  await expect(total(page, 'Sales tax (20%)')).toHaveText('$12.80');
  await expect(total(page, 'Total')).toHaveText('$76.80');
});

test('adds and removes items by keyboard', async ({ page }) => {
  await page.getByRole('button', { name: 'Add item' }).press('Enter');
  await expect(item(page, 2).getByLabel('Description')).toBeFocused();

  await page.getByRole('button', { name: 'Remove item 2' }).press('Enter');
  await expect(item(page, 1).getByLabel('Description')).toBeFocused();
  await expect(item(page, 2)).toHaveCount(0);
});

for (const colorScheme of ['light', 'dark'] as const) {
  test(`has no accessibility violation in the ${colorScheme} colours, with a warning and an error`, async ({
    page,
  }) => {
    await page.emulateMedia({ colorScheme });
    await page.getByLabel('Seller name').focus();
    await page.getByLabel('Tax rate').fill('-1');
    await page.getByLabel('Tax rate').blur();
    await expect(page.getByText('1 value needs correction.')).toBeVisible();

    const { violations } = await new AxeBuilder({ page }).analyze();

    expect(violations).toStrictEqual([]);
  });
}

test('fits a narrow phone with long texts and amounts', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 568 });
  await chooseCurrency(page, 'KWD');
  await item(page, 1).getByLabel('Description').fill('W'.repeat(80));
  await item(page, 1).getByLabel('Price').fill('999999999999.999');
  await expect(total(page, 'Total')).toHaveText('KWD 999,999,999,999.999');

  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

  expect(overflow).toBeLessThanOrEqual(0);
});
