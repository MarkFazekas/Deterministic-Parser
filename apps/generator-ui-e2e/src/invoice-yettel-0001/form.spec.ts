import { AxeBuilder } from '@axe-core/playwright';

import { chooseCurrency, item, total } from '../form-parts';
import { expect, test } from '../test';
import { payment, section } from './fill-form';

// What only this page has. The tests of Wise Web cover the shared fields and the shell.

// Without animations, which would leave colours and positions half way.
test.use({ timezoneId: 'Pacific/Auckland', contextOptions: { reducedMotion: 'reduce' } });

test.beforeEach(async ({ page }) => {
  // Still the day before in UTC.
  await page.clock.setFixedTime(new Date('2027-03-09T09:00:00+13:00'));
  await page.goto('./#/invoice/yettel/0001');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Yettel invoice');
});

test('starts with today and one section with one item', async ({ page }) => {
  await expect(page.getByLabel('Date of issue')).toHaveValue('2027-03-09');
  await expect(page.getByLabel('Date of issue')).toHaveAccessibleDescription(/Prints as 2027\.03\.09\./);
  await expect(page.getByLabel('Due date')).toHaveValue('');
  await expect(item(page, 1).getByLabel('Description')).toHaveValue('');
  await expect(section(page, 2)).toHaveCount(0);
});

test('calculates as the invoice prints it', async ({ page }) => {
  await item(page, 1).getByLabel('Unit price').fill('4100.4');
  await item(page, 1).getByLabel('Quantity').fill('15/30');
  await item(page, 1).getByLabel('VAT rate').fill('20');
  await page.getByLabel('Balance after the previous invoice').fill('80');

  await expect(total(page, 'Total')).toHaveText('2 460,24 Ft');
  await expect(total(page, 'To pay')).toHaveText('2 460,00 Ft');
  await expect(total(page, 'Closing balance')).toHaveText('2540,00 Ft');
});

test('adds and removes sections, items and payments by keyboard', async ({ page }) => {
  await page.getByRole('button', { name: 'Add section' }).press('Enter');
  await expect(section(page, 2).getByLabel('Phone number')).toBeFocused();

  await page.getByRole('button', { name: 'Add item to section 2' }).press('Enter');
  await expect(item(page, 2).getByLabel('Description')).toBeFocused();

  await page.getByRole('button', { name: 'Remove section 2' }).press('Enter');
  await expect(section(page, 1).getByLabel('Phone number')).toBeFocused();
  await expect(section(page, 2)).toHaveCount(0);

  await page.getByRole('button', { name: 'Add payment' }).press('Enter');
  await expect(payment(page, 1).getByLabel('Date of the payment')).toBeFocused();
  await page.getByRole('button', { name: 'Remove payment 1' }).press('Enter');
  await expect(page.getByRole('button', { name: 'Add payment' })).toBeFocused();
});

for (const colorScheme of ['light', 'dark'] as const) {
  test(`has no accessibility violation in the ${colorScheme} colours, with a warning and an error`, async ({
    page,
  }) => {
    await page.emulateMedia({ colorScheme });
    await page.getByRole('button', { name: 'Add payment' }).click();
    await page.getByLabel('Seller name').focus();
    await item(page, 1).getByLabel('Unit price').fill('x');
    await item(page, 1).getByLabel('Unit price').blur();
    await expect(page.getByText('Must be a number such as 1249.50, without sign').first()).toBeVisible();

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
  await expect(total(page, 'To pay')).toHaveText('175 308 643 110 000,00 €');

  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

  expect(overflow).toBeLessThanOrEqual(0);
});
