import { AxeBuilder } from '@axe-core/playwright';

import { chooseCurrency, item, total } from '../form-parts';
import { expect, test } from '../test';

// What only this page has. The tests of Wise Web cover the shared fields and the shell.

// Without animations, which would leave colours and positions half way.
test.use({ timezoneId: 'Pacific/Auckland', contextOptions: { reducedMotion: 'reduce' } });

test.beforeEach(async ({ page }) => {
  // Still the day before in UTC.
  await page.clock.setFixedTime(new Date('2027-03-09T09:00:00+13:00'));
  await page.goto('./#/invoice/libristo/0001');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Libristo invoice');
});

test('starts with today and one item', async ({ page }) => {
  await expect(page.getByLabel('Date of issue')).toHaveValue('2027-03-09');
  await expect(page.getByLabel('Date of issue')).toHaveAccessibleDescription(/Prints as 2027\.03\.09/);
  await expect(page.getByLabel('Date of supply')).toHaveValue('');
  await expect(item(page, 1).getByLabel('Description')).toHaveValue('');
});

test('calculates as the invoice prints it', async ({ page }) => {
  await item(page, 1).getByLabel('Price').fill('4863.5');
  await page.getByLabel('Discount', { exact: true }).fill('35');
  await page.getByLabel('Currency of the VAT summary').fill('CZK');
  await page.getByLabel('Exchange rate').fill('0.07');

  await expect(total(page, 'Discount')).toHaveText('-35,00 Ft');
  await expect(total(page, 'Rounding')).toHaveText('1,50 Ft');
  await expect(total(page, 'Total without VAT')).toHaveText('4 830,00 Ft');
  await expect(total(page, 'In the VAT summary')).toHaveText('338,11 Kč');
});

test('hides in an order what only an invoice has', async ({ page }) => {
  await page.getByLabel('Kind of document').selectOption('order');

  await expect(page.getByLabel('Invoice number')).toHaveCount(0);
  await expect(page.getByLabel('Date of supply')).toHaveCount(0);
  await expect(page.getByRole('heading', { name: 'VAT summary' })).toHaveCount(0);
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
    await item(page, 1).getByLabel('Price').fill('x');
    await item(page, 1).getByLabel('Price').blur();
    await expect(page.getByText('Must be a number such as 1249.50').first()).toBeVisible();

    const { violations } = await new AxeBuilder({ page }).analyze();

    expect(violations).toStrictEqual([]);
  });
}

test('fits a narrow phone with long texts and amounts', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 568 });
  await chooseCurrency(page, 'EUR');
  await item(page, 1).getByLabel('Description').fill('W'.repeat(80));
  await item(page, 1).getByLabel('Price').fill('876543215.55');
  await expect(total(page, 'Total without VAT')).toHaveText('876 543 215,55 €');

  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

  expect(overflow).toBeLessThanOrEqual(0);
});
