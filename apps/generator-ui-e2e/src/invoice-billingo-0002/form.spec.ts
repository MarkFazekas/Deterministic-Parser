import { AxeBuilder } from '@axe-core/playwright';

import { item, total } from '../form-parts';
import { expect, test } from '../test';

// What only this page has. The tests of version 0001 cover the parts that both share.

// Without animations, which would leave colours and positions half way.
test.use({ contextOptions: { reducedMotion: 'reduce' } });

test.beforeEach(async ({ page }) => {
  await page.goto('./#/invoice/billingo/0002');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Billingo invoice, older design');
});

test('calculates with the chosen rounding', async ({ page }) => {
  await item(page, 1).getByLabel('Net unit price').fill('0.4');
  await page.getByRole('button', { name: 'Add item' }).click();
  await item(page, 2).getByLabel('Net unit price').fill('0.4');
  await expect(total(page, 'Total due')).toHaveText('0 Ft');

  await page.getByLabel('Rounding of the items').selectOption('two-decimals');

  await expect(total(page, 'Total due')).toHaveText('1 Ft');
});

for (const colorScheme of ['light', 'dark'] as const) {
  test(`has no accessibility violation in the ${colorScheme} colours, with an error`, async ({ page }) => {
    await page.emulateMedia({ colorScheme });
    await page.getByLabel('Number of the earlier document').fill('RP-2028-409');
    await page.getByLabel('Number of the earlier document').blur();
    await page.getByLabel('Kind of document').selectOption('advance-invoice');
    await expect(page.getByText('an advance invoice cannot have it')).toBeVisible();

    const { violations } = await new AxeBuilder({ page }).analyze();

    expect(violations).toStrictEqual([]);
  });
}
