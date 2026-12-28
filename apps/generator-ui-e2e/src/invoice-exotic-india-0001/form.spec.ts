import { AxeBuilder } from '@axe-core/playwright';

import { chooseCurrency, fillItem, item, total } from '../form-parts';
import { expect, test } from '../test';

// What only this page has. The tests of Wise Web cover the items, the fields and the shell, which the pages share.

// Without animations, which would leave colours and positions half way.
test.use({ timezoneId: 'Pacific/Auckland', contextOptions: { reducedMotion: 'reduce' } });

test.beforeEach(async ({ page }) => {
  // Still the day before in UTC.
  await page.clock.setFixedTime(new Date('2027-03-14T09:00:00+13:00'));
  await page.goto('./#/invoice/exotic-india/0001');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Exotic India invoice');
});

test('starts today in US dollar, and shows the date and the amounts as printed', async ({ page }) => {
  await expect(page.getByLabel('Date')).toHaveValue('2027-03-14');
  await expect(page.getByLabel('Date')).toHaveAccessibleDescription('Prints as Mar 14, 2027 (14 March 2027)');

  await fillItem(item(page, 1), 'Teapot', '12.35', '4');
  await page.getByLabel('Coupon').fill('9');
  await expect(total(page, 'Adjustments (Coupon)')).toHaveText('(-)$9');
  await expect(total(page, 'Order Total')).toHaveText('$40.40');

  await chooseCurrency(page, 'EUR');
  await expect(total(page, 'Order Total')).toHaveText('€40,40');
});

for (const colorScheme of ['light', 'dark'] as const) {
  test(`has no accessibility violation in the ${colorScheme} colours, with a warning and an error`, async ({
    page,
  }) => {
    await page.emulateMedia({ colorScheme });
    await page.getByLabel('Your address').focus();
    await page.getByLabel('Coupon').fill('-1');
    await page.getByLabel('Coupon').blur();
    await expect(page.getByText('1 value needs correction.')).toBeVisible();

    const { violations } = await new AxeBuilder({ page }).analyze();

    expect(violations).toStrictEqual([]);
  });
}

for (const width of [320, 800, 1280]) {
  test(`fits a window ${String(width)} pixels wide with long texts and amounts`, async ({ page }) => {
    await page.setViewportSize({ width, height: 568 });
    await chooseCurrency(page, 'KWD');
    await fillItem(item(page, 1), 'W'.repeat(80), '999999999999.999999', '999999999.999999');
    await expect(total(page, 'Order Total')).toHaveText('KWD 999999999999998999000');

    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

    expect(overflow).toBeLessThanOrEqual(0);
  });
}
