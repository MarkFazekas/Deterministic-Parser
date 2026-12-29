import { AxeBuilder } from '@axe-core/playwright';

import { chooseCurrency, item, total } from '../form-parts';
import { expect, test } from '../test';
import { section } from './fill-form';

// What only this page has. The tests of Wise Web cover the shared fields and the shell.

// Without animations, which would leave colours and positions half way.
test.use({ timezoneId: 'Pacific/Auckland', contextOptions: { reducedMotion: 'reduce' } });

test.beforeEach(async ({ page }) => {
  // Still the day before in UTC.
  await page.clock.setFixedTime(new Date('2027-03-09T09:00:00+13:00'));
  await page.goto('./#/invoice/netfone/0001');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Netfone invoice');
});

test('starts with today and one section with one item', async ({ page }) => {
  await expect(page.getByLabel('Date of issue')).toHaveValue('2027-03-09');
  await expect(page.getByLabel('Date of issue')).toHaveAccessibleDescription(/Prints as 2027\.03\.09/);
  await expect(page.getByLabel('Due date')).toHaveValue('');
  await expect(item(page, 1).getByLabel('Description')).toHaveValue('');
  await expect(section(page, 2)).toHaveCount(0);
});

test('calculates as the invoice prints it', async ({ page }) => {
  await item(page, 1).getByLabel('Unit price').fill('150.5');
  await item(page, 1).getByLabel('Duration').fill('4:30');
  await item(page, 1).getByLabel('VAT rate').fill('20');

  await expect(total(page, 'Net')).toHaveText('678 Ft');
  await expect(total(page, 'VAT 20%')).toHaveText('135 Ft');
  await expect(total(page, 'To be paid')).toHaveText('813 Ft');
});

test('adds and removes sections and items by keyboard', async ({ page }) => {
  await page.getByRole('button', { name: 'Add section' }).press('Enter');
  await expect(section(page, 2).getByLabel('Contract number')).toBeFocused();

  await page.getByRole('button', { name: 'Add item to section 2' }).press('Enter');
  await expect(item(page, 2).getByLabel('Description')).toBeFocused();

  await page.getByRole('button', { name: 'Remove section 2' }).press('Enter');
  await expect(section(page, 1).getByLabel('Contract number')).toBeFocused();
  await expect(section(page, 2)).toHaveCount(0);
});

for (const colorScheme of ['light', 'dark'] as const) {
  test(`has no accessibility violation in the ${colorScheme} colours, with a warning and an error`, async ({
    page,
  }) => {
    await page.emulateMedia({ colorScheme });
    await page.getByLabel('Seller name').focus();
    await item(page, 1).getByLabel('Unit price').fill('x');
    await item(page, 1).getByLabel('Unit price').blur();
    await expect(page.getByText('Must be a number such as 1249.50 or -1249.50').first()).toBeVisible();

    const { violations } = await new AxeBuilder({ page }).analyze();

    expect(violations).toStrictEqual([]);
  });
}

test('fits a narrow phone with long texts and amounts', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 568 });
  await chooseCurrency(page, 'EUR');
  await section(page, 1).getByLabel('Name of the group').fill('W'.repeat(80));
  await item(page, 1).getByLabel('Description').fill('W'.repeat(80));
  await item(page, 1).getByLabel('Quantity').fill('200000');
  await item(page, 1).getByLabel('Unit price').fill('876543215.55');
  await expect(total(page, 'To be paid')).toHaveText('175 308 643 110 000 €');

  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

  expect(overflow).toBeLessThanOrEqual(0);
});
