import { AxeBuilder } from '@axe-core/playwright';

import { item, total } from '../form-parts';
import { expect, test } from '../test';

// What only this page has. The tests of version 0001 cover the parts that all versions share.

// Without animations, which would leave colours and positions half way.
test.use({ contextOptions: { reducedMotion: 'reduce' } });

test.beforeEach(async ({ page }) => {
  await page.goto('./#/invoice/billingo/0003');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Billingo invoice, blue design');
});

test('adds the rows with their decimals and shows whole forints', async ({ page }) => {
  await item(page, 1).getByLabel('Net unit price').fill('0.4');
  await expect(total(page, 'Total due')).toHaveText('0 Ft');

  await page.getByRole('button', { name: 'Add item' }).click();
  await item(page, 2).getByLabel('Net unit price').fill('0.4');

  await expect(total(page, 'Total due')).toHaveText('1 Ft');
});

for (const colorScheme of ['light', 'dark'] as const) {
  test(`has no accessibility violation in the ${colorScheme} colours, with an error`, async ({ page }) => {
    await page.emulateMedia({ colorScheme });
    await item(page, 1).getByLabel('VAT code').fill('NTX');
    await item(page, 1).getByLabel('VAT rate').fill('20');
    await item(page, 1).getByLabel('VAT rate').blur();
    await expect(page.getByText('Must be left out when the item has a vatCode').first()).toBeVisible();

    const { violations } = await new AxeBuilder({ page }).analyze();

    expect(violations).toStrictEqual([]);
  });
}
