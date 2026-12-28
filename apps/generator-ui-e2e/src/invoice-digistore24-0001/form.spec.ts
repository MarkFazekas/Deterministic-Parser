import { AxeBuilder } from '@axe-core/playwright';

import { saveFile } from '../document-files';
import { chooseCurrency, fillItem, item, total } from '../form-parts';
import { expect, test } from '../test';

// What only this page has. The tests of Wise Web cover the items, the fields and the shell, which the pages share.

// Without animations, which would leave colours and positions half way.
test.use({ timezoneId: 'Pacific/Auckland', contextOptions: { reducedMotion: 'reduce' } });

test.beforeEach(async ({ page }) => {
  // Still the day before in UTC.
  await page.clock.setFixedTime(new Date('2027-03-14T09:00:00+13:00'));
  await page.goto('./#/invoice/digistore24/0001');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Digistore24 invoice');
});

test('starts as an invoice of today in US dollar, and shows both dates as printed', async ({ page }) => {
  await expect(page.getByLabel('Kind')).toHaveValue('invoice');
  await expect(page.getByLabel('Date of issue')).toHaveValue('2027-03-14');
  await expect(page.getByLabel('Date of issue')).toHaveAccessibleDescription('Prints as 03/14/2027 (14 March 2027)');
  await page.getByLabel('Date of the service').fill('2027-03-15');
  await expect(page.getByLabel('Date of the service')).toHaveAccessibleDescription(
    'Prints as 03/15/2027 (15 March 2027)',
  );
});

test('turns an invoice into a credit note and back', async ({ page }) => {
  await fillItem(item(page, 1), 'Course', '80', '2');
  await page.getByLabel('Discount in percent').fill('12.5');
  await page.getByLabel('Tax rate').fill('10');
  await expect(total(page, 'Discount')).toHaveText('USD -20.00');
  await expect(total(page, 'Net sum')).toHaveText('USD 140.00');
  await expect(total(page, 'VAT (10%)')).toHaveText('USD 14.00');
  await expect(total(page, 'Total sum')).toHaveText('USD 154.00');

  await page.getByLabel('Kind').selectOption('Credit note');
  await page.getByLabel('Number of the original invoice').fill('INV-1');
  await expect(item(page, 1)).toContainText('USD -160.00');
  await expect(total(page, 'Payout amount')).toHaveText('USD -154.00');
  const creditNote = await saveFile(page);
  expect(JSON.parse(creditNote.text)).toMatchObject({ originalInvoiceNumber: 'INV-1' });

  await page.getByLabel('Kind').selectOption('Invoice');
  await expect(page.getByLabel('Number of the original invoice')).toBeHidden();
  const invoice = await saveFile(page);
  expect(JSON.parse(invoice.text)).not.toHaveProperty('originalInvoiceNumber');
});

test('goes from item to item by keyboard, starting with the product number', async ({ page }) => {
  await item(page, 1).getByLabel('Product no.').focus();
  for (const text of ['100234', 'Course', '95']) {
    await page.keyboard.type(text);
    await page.keyboard.press('Tab');
  }
  await page.keyboard.press('Enter');
  await expect(item(page, 2).getByLabel('Product no.')).toBeFocused();
  await page.keyboard.type('100235');

  const { text } = await saveFile(page);

  expect(JSON.parse(text)).toMatchObject({
    items: [
      { productNumber: '100234', description: 'Course', unitCost: '95', quantity: '1' },
      { productNumber: '100235', quantity: '1' },
    ],
  });
});

for (const colorScheme of ['light', 'dark'] as const) {
  test(`has no accessibility violation in the ${colorScheme} colours, with a warning and an error`, async ({
    page,
  }) => {
    await page.emulateMedia({ colorScheme });
    await page.getByLabel('Kind').selectOption('Credit note');
    await page.getByLabel('Your name').focus();
    await page.getByLabel('Tax rate').fill('-1');
    await page.getByLabel('Tax rate').blur();
    await expect(page.getByText('1 value needs correction.')).toBeVisible();

    const { violations } = await new AxeBuilder({ page }).analyze();

    expect(violations).toStrictEqual([]);
  });
}

for (const width of [320, 800, 1280]) {
  test(`fits a window ${String(width)} pixels wide with long texts and amounts`, async ({ page }) => {
    await page.setViewportSize({ width, height: 568 });
    await chooseCurrency(page, 'KWD');
    await item(page, 1).getByLabel('Product no.').fill('W'.repeat(30));
    await fillItem(item(page, 1), 'W'.repeat(80), '999999999999.999999', '999999999.999999');
    await expect(total(page, 'Net sum')).toHaveText('KWD 999,999,999,999,998,999,000.000');

    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

    expect(overflow).toBeLessThanOrEqual(0);
  });
}
