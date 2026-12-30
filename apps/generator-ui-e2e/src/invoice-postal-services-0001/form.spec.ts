import { AxeBuilder } from '@axe-core/playwright';

import { chooseCurrency, item, total } from '../form-parts';
import { expect, test } from '../test';
import { office } from './fill-form';

// What only this page has. The tests of Wise Web cover the shared fields and the shell.

// Without animations, which would leave colours and positions half way.
test.use({ timezoneId: 'Pacific/Auckland', contextOptions: { reducedMotion: 'reduce' } });

test.beforeEach(async ({ page }) => {
  // Still the day before in UTC.
  await page.clock.setFixedTime(new Date('2027-03-09T09:00:00+13:00'));
  await page.goto('./#/invoice/postal-services/0001');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Postal Services invoice');
});

test('starts with today, one item and no post office', async ({ page }) => {
  await expect(page.getByLabel('Date of issue')).toHaveValue('2027-03-09');
  await expect(page.getByLabel('Date of issue')).toHaveAccessibleDescription(/Prints as 2027\.03\.09 /);
  await expect(page.getByLabel('Due date')).toHaveValue('');
  await expect(item(page, 1).getByLabel('Description')).toHaveValue('');
  await expect(office(page, 1)).toHaveCount(0);
});

test('calculates as the invoice prints it', async ({ page }) => {
  await item(page, 1).getByLabel('Price', { exact: true }).fill('36420');
  await item(page, 1).getByLabel('Units per price').fill('1000');
  await item(page, 1).getByLabel('Quantity').fill('250');
  await item(page, 1).getByLabel('VAT rate').fill('20');

  await expect(total(page, 'Net')).toHaveText('9.105 HUF');
  await expect(total(page, 'Total')).toHaveText('10.926 HUF');
});

test('adds and removes items, post offices and days by keyboard', async ({ page }) => {
  await page.getByRole('button', { name: 'Add item' }).press('Enter');
  await expect(item(page, 2).getByLabel('Description')).toBeFocused();
  await page.getByRole('button', { name: 'Remove item 2' }).press('Enter');
  await expect(item(page, 1).getByLabel('Description')).toBeFocused();

  await page.getByRole('button', { name: 'Add post office' }).press('Enter');
  await expect(office(page, 1).getByLabel('Name of the post office')).toBeFocused();
  await page.getByRole('button', { name: 'Add day to post office 1' }).press('Enter');
  await expect(office(page, 1).getByLabel('Date of the day').nth(1)).toBeFocused();
  await page.getByRole('button', { name: 'Remove day 2 of post office 1' }).press('Enter');
  await expect(office(page, 1).getByLabel('Date of the day')).toHaveCount(1);
  await expect(office(page, 1).getByLabel('Date of the day')).toBeFocused();
  await page.getByRole('button', { name: 'Remove post office 1' }).press('Enter');
  await expect(page.getByRole('button', { name: 'Add post office' })).toBeFocused();
});

for (const colorScheme of ['light', 'dark'] as const) {
  test(`has no accessibility violation in the ${colorScheme} colours, with a warning and an error`, async ({
    page,
  }) => {
    await page.emulateMedia({ colorScheme });
    await page.getByRole('button', { name: 'Add post office' }).click();
    await page.getByLabel('Seller name').focus();
    await item(page, 1).getByLabel('Price', { exact: true }).fill('x');
    await item(page, 1).getByLabel('Price', { exact: true }).blur();
    await expect(page.getByText('Must be a number such as 1249.50, without sign').first()).toBeVisible();

    const { violations } = await new AxeBuilder({ page }).analyze();

    expect(violations).toStrictEqual([]);
  });
}

test('fits a narrow phone with long texts and amounts', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 568 });
  await chooseCurrency(page, 'EUR');
  await item(page, 1).getByLabel('Description').fill('W'.repeat(80));
  await item(page, 1).getByLabel('Quantity').fill('20000');
  await item(page, 1).getByLabel('Price', { exact: true }).fill('8765432.55');
  await page.getByRole('button', { name: 'Add post office' }).click();
  await office(page, 1).getByLabel('Name of the post office').fill('W'.repeat(80));
  await expect(total(page, 'Total')).toHaveText('175.308.651.000,00 EUR');

  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

  expect(overflow).toBeLessThanOrEqual(0);
});
