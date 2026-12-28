import { AxeBuilder } from '@axe-core/playwright';

import { chooseCurrency, currencyField, item, total } from '../form-parts';
import { expect, test } from '../test';

// What only this page has. The tests of Wise Web cover the shared fields and the shell.

// Without animations, which would leave colours and positions half way.
test.use({ timezoneId: 'Pacific/Auckland', contextOptions: { reducedMotion: 'reduce' } });

test.beforeEach(async ({ page }) => {
  // Still the day before in UTC.
  await page.clock.setFixedTime(new Date('2026-12-27T09:00:00+13:00'));
  await page.goto('./#/invoice/elopage/0001');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('elopage invoice');
});

test('starts with today, euro, English and one item', async ({ page }) => {
  await expect(page.getByLabel('Invoice date', { exact: true })).toHaveValue('2026-12-27');
  await expect(currencyField(page)).toHaveValue('EUR - Euro');
  await expect(page.getByLabel('Language of the labels')).toHaveValue('en');
  await expect(item(page, 1).getByLabel('Quantity')).toHaveValue('1');
});

test('calculates as the invoice prints it, also as a cancellation', async ({ page }) => {
  await item(page, 1).getByLabel('Net unit cost').fill('1200,5');
  await item(page, 1).getByLabel('Net discount').fill('200.5');
  await page.getByLabel('VAT rate', { exact: true }).fill('10');

  await expect(item(page, 1)).toContainText('1.320,55 €');
  await expect(total(page, 'Net')).toHaveText('1.000,00 €');
  await expect(total(page, 'VAT (10,00 %)')).toHaveText('100,00 €');
  await expect(total(page, 'Total')).toHaveText('1.100,00 €');

  await page.getByLabel('Kind').selectOption('Cancellation of an invoice');
  await expect(total(page, 'Total')).toHaveText('-1.100,00 €');
});

test('adds and removes items by keyboard', async ({ page }) => {
  await page.getByRole('button', { name: 'Add item' }).press('Enter');
  await expect(item(page, 2).getByLabel('Description')).toBeFocused();

  await page.getByRole('button', { name: 'Remove item 2' }).press('Enter');
  await expect(item(page, 1).getByLabel('Description')).toBeFocused();
  await expect(item(page, 2)).toHaveCount(0);
});

test('leads to a value that another one needs', async ({ page }) => {
  await page.getByLabel('Reverse charge country').fill('Testland');
  await page.getByRole('button', { name: 'Correct 1 value to print' }).click();

  await expect(page.getByLabel('VAT rate there')).toBeFocused();
  await page.keyboard.press('Tab');
  await expect(page.getByLabel('VAT rate there')).toHaveAccessibleDescription(/^Is required with the country/);
});

for (const colorScheme of ['light', 'dark'] as const) {
  test(`has no accessibility violation in the ${colorScheme} colours, with a warning and an error`, async ({
    page,
  }) => {
    await page.emulateMedia({ colorScheme });
    await page.getByLabel('Your name').focus();
    await page.getByLabel('VAT rate', { exact: true }).fill('-1');
    await page.getByLabel('VAT rate', { exact: true }).blur();
    await expect(page.getByText('1 value needs correction.')).toBeVisible();

    const { violations } = await new AxeBuilder({ page }).analyze();

    expect(violations).toStrictEqual([]);
  });
}

test('fits a narrow phone with long texts and amounts', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 568 });
  await chooseCurrency(page, 'KWD');
  await item(page, 1).getByLabel('Description').fill('W'.repeat(80));
  await item(page, 1).getByLabel('Net unit cost').fill('999999999999.999999');
  await item(page, 1).getByLabel('Quantity').fill('999999999.999999');
  await expect(total(page, 'Net')).toHaveText('999.999.999.999.998.999.000,000 KWD');

  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

  expect(overflow).toBeLessThanOrEqual(0);
});
