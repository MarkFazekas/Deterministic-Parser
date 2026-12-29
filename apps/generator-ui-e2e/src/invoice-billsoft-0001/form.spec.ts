import { AxeBuilder } from '@axe-core/playwright';

import { chooseCurrency, item, total } from '../form-parts';
import { expect, test } from '../test';

// What only this page has. The tests of Wise Web cover the shared fields and the shell.

// Without animations, which would leave colours and positions half way.
test.use({ timezoneId: 'Pacific/Auckland', contextOptions: { reducedMotion: 'reduce' } });

test.beforeEach(async ({ page }) => {
  // Still the day before in UTC.
  await page.clock.setFixedTime(new Date('2027-03-09T09:00:00+13:00'));
  await page.goto('./#/invoice/billsoft/0001');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Billsoft invoice');
});

test('starts with today and one item', async ({ page }) => {
  await expect(page.getByLabel('Date of issue')).toHaveValue('2027-03-09');
  await expect(page.getByLabel('Date of issue')).toHaveAccessibleDescription(/Prints as 2027-03-09/);
  await expect(page.getByLabel('Due date')).toHaveValue('');
  await expect(item(page, 1).getByLabel('Description')).toHaveValue('');
});

test('calculates as the invoice prints it', async ({ page }) => {
  await item(page, 1).getByLabel('Unit price').fill('48.7');
  await item(page, 1).getByLabel('Quantity').fill('5');
  await item(page, 1).getByLabel('VAT rate').fill('20');

  await expect(total(page, 'Net')).toHaveText('244');
  await expect(total(page, 'VAT 20 %')).toHaveText('49');
  await expect(total(page, 'Total amount payable')).toHaveText('293 Ft');
});

test('offers a paid proforma only for an invoice', async ({ page }) => {
  await expect(page.getByLabel('Paid proforma')).toBeVisible();

  await page.getByLabel('Kind of document').selectOption('proforma');

  await expect(page.getByLabel('Paid proforma')).toHaveCount(0);
  await expect(page.getByText('Prints once, without a copy')).toBeVisible();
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
    await item(page, 1).getByLabel('Unit price').fill('x');
    await item(page, 1).getByLabel('Unit price').blur();
    await expect(page.getByText('Must be a number such as 1249.50').first()).toBeVisible();

    const { violations } = await new AxeBuilder({ page }).analyze();

    expect(violations).toStrictEqual([]);
  });
}

test('fits a narrow phone with long texts and amounts', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 568 });
  await chooseCurrency(page, 'EUR');
  await item(page, 1).getByLabel('Description').fill('W'.repeat(80));
  await item(page, 1).getByLabel('Quantity').fill('200000');
  await item(page, 1).getByLabel('Unit price').fill('876543215.55');
  await expect(total(page, 'Total amount payable')).toHaveText('175 308 643 110 000.00 €');

  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

  expect(overflow).toBeLessThanOrEqual(0);
});
