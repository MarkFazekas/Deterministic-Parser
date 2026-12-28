import { AxeBuilder } from '@axe-core/playwright';

import { chooseCurrency, total } from '../form-parts';
import { expect, test } from '../test';

// What only this page has. The tests of Wise Web cover the fields and the shell, which all pages share.

// Without animations, which would leave colours and positions half way.
test.use({ timezoneId: 'Pacific/Auckland', contextOptions: { reducedMotion: 'reduce' } });

test.beforeEach(async ({ page }) => {
  // Still the day before in UTC.
  await page.clock.setFixedTime(new Date('2027-03-09T09:00:00+13:00'));
  await page.goto('./#/invoice/teachable/0001');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Teachable receipt');
});

test('starts with today and the look of the original', async ({ page }) => {
  await expect(page.getByLabel('Purchase date')).toHaveValue('2027-03-09');
  await expect(page.getByLabel('Issue date')).toHaveAccessibleDescription(/^Prints as 09 Mar 2027/);
  await expect(page.getByLabel('Name of the number')).toHaveValue('Order Number');
  await expect(page.getByLabel('Print the school name above the title')).toBeChecked();
});

test('calculates the discount and the tax as the receipt prints them', async ({ page }) => {
  await page.getByLabel('Price').fill('64');
  await page.getByLabel('Discount', { exact: true }).fill('12.80');
  await page.getByLabel('Discount code').fill('WELCOME');
  await page.getByLabel('Tax rate').fill('20');

  await expect(total(page, 'Price')).toHaveText('$64');
  await expect(total(page, 'Discount (WELCOME)')).toHaveText('-$12.80');
  await expect(total(page, 'Tax (20.0%)')).toHaveText('$10.24');
  await expect(total(page, 'Total (USD)')).toHaveText('$61.44');
});

test('refuses a tax rate with reverse charge', async ({ page }) => {
  await page.getByLabel('Tax rate').fill('20');
  await page.getByLabel('Reverse charge').check();
  await page.getByRole('button', { name: 'Correct 1 value to print' }).click();

  await expect(page.getByLabel('Tax rate')).toBeFocused();
  await expect(page.getByLabel('Tax rate')).toHaveAccessibleDescription(/Must be left out with reverse charge/);
});

for (const colorScheme of ['light', 'dark'] as const) {
  test(`has no accessibility violation in the ${colorScheme} colours, with an error`, async ({ page }) => {
    await page.emulateMedia({ colorScheme });
    await page.getByLabel('Price').fill('x');
    await page.getByLabel('Price').blur();
    await expect(page.getByText('1 value needs correction.')).toBeVisible();

    const { violations } = await new AxeBuilder({ page }).analyze();

    expect(violations).toStrictEqual([]);
  });
}

test('fits a narrow phone with long texts and amounts', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 568 });
  await chooseCurrency(page, 'KWD');
  await page.getByLabel('Price').fill('999999999999.999');
  await page.getByLabel('Discount', { exact: true }).fill('1');
  await page.getByLabel('Discount code').fill('W'.repeat(80));
  await expect(total(page, 'Subtotal')).toHaveText('KWD 999,999,999,998.999');

  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

  expect(overflow).toBeLessThanOrEqual(0);
});
