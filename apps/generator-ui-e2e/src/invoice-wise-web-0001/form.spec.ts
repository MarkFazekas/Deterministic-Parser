import { AxeBuilder } from '@axe-core/playwright';
import type { Locator, Page } from '@playwright/test';

import { currencyField, fillItem, item, total } from '../form-parts';
import { expect, test } from '../test';

// The smallest PNG file: one transparent pixel.
const pixel = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==',
  'base64',
);

// Without animations, which would leave colours and positions half way.
test.use({ timezoneId: 'Pacific/Auckland', contextOptions: { reducedMotion: 'reduce' } });

test.beforeEach(async ({ page }) => {
  // Still the day before in UTC.
  await page.clock.setFixedTime(new Date('2026-12-27T09:00:00+13:00'));
  await page.goto('./#/invoice/wise-web/0001');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Wise Web invoice');
});

async function centerOf(locator: Locator): Promise<readonly [number, number]> {
  const box = await locator.boundingBox();
  if (!box) {
    throw new Error('Not visible');
  }
  return [box.x + box.width / 2, box.y + box.height / 2];
}

async function fillThreeItems(page: Page): Promise<void> {
  for (const [index, description] of ['First', 'Second', 'Third'].entries()) {
    if (index > 0) {
      await page.getByRole('button', { name: 'Add item' }).click();
      await expect(item(page, index + 1).getByLabel('Description')).toBeFocused();
    }
    await fillItem(item(page, index + 1), description, String(index + 1), '1');
  }
}

async function expectOrder(page: Page, descriptions: readonly string[]): Promise<void> {
  for (const [index, description] of descriptions.entries()) {
    await expect(item(page, index + 1).getByLabel('Description')).toHaveValue(description);
  }
  await expect(page.getByRole('group', { name: /^Item \d+$/ })).toHaveCount(descriptions.length);
}

test('starts with today, a due date 15 days later, US dollar and the settings of Wise', async ({ page }) => {
  await expect(page.getByLabel('Date of issue')).toHaveValue('2026-12-27');
  await expect(page.getByLabel('Due date')).toHaveValue('2027-01-11');
  await expect(currencyField(page)).toHaveValue('USD - US Dollar');
  await expect(page.getByLabel('Rounding')).toHaveValue('match-wise');
  await expect(page.getByLabel('Date format')).toHaveValue('DD/MM/YYYY');
  await expect(page.getByText('Prints as 11/01/2027')).toBeVisible();
});

test('calculates while the user types, although another field is wrong', async ({ page }) => {
  await page.getByLabel('Date of issue').fill('');
  await fillItem(item(page, 1), 'Measured work', '10.555', '3');
  await page.getByLabel('Discount').fill('5');
  await page.getByLabel('Tax rate').fill('10');
  await page.getByLabel('Shipping').fill('7');

  await expect(item(page, 1)).toContainText('31.665');
  await expect(total(page, 'Subtotal')).toHaveText('$ 31.67');
  await expect(total(page, 'Discount')).toHaveText('$ -5');
  await expect(total(page, 'Tax (10 %)')).toHaveText('$ 2.67');
  await expect(total(page, 'Invoice total')).toHaveText('US$ 36.33');

  await page.getByLabel('Rounding').selectOption('Per line');
  await expect(item(page, 1)).toContainText('31.67');
  await expect(total(page, 'Invoice total')).toHaveText('US$ 36.34');
});

test('fills in several items with the keyboard alone', async ({ page }) => {
  await item(page, 1).getByLabel('Description').focus();
  for (const [description, unitCost, quantity] of [
    ['Consulting', '95', '7.5'],
    ['Widget', '12,5', '40'],
  ] as const) {
    await page.keyboard.type(description);
    await page.keyboard.press('Tab');
    await page.keyboard.type(unitCost);
    await page.keyboard.press('Tab');
    // The browser selects the 1 that is there, so typing replaces it.
    await page.keyboard.type(quantity);
    await page.keyboard.press('Enter');
    await expect(page.getByRole('textbox', { name: 'Description' }).last()).toBeFocused();
  }

  await expectOrder(page, ['Consulting', 'Widget', '']);
  await expect(total(page, 'Subtotal')).toHaveText('$ 1,212.50');
});

test('moves and removes items with the keyboard, keeps the focus and tells screen readers', async ({ page }) => {
  await fillThreeItems(page);

  await page.getByRole('button', { name: 'Move item 1', exact: true }).press('Enter');
  await expect(page.getByRole('menuitem', { name: 'Move up' })).toBeDisabled();
  await page.keyboard.press('ArrowDown');
  await expect(page.getByRole('menuitem', { name: 'Move down' })).toBeFocused();
  await page.keyboard.press('Enter');
  await expectOrder(page, ['Second', 'First', 'Third']);
  await expect(page.getByRole('button', { name: 'Move item 2', exact: true })).toBeFocused();
  await expect(page.locator('.cdk-live-announcer-element')).toHaveText('Item moved to position 2 of 3');

  await page.keyboard.press('Enter');
  await expect(page.getByRole('menuitem', { name: 'Move up' })).toBeFocused();
  await page.keyboard.press('Enter');
  await expectOrder(page, ['First', 'Second', 'Third']);
  await expect(page.getByRole('button', { name: 'Move item 1', exact: true })).toBeFocused();

  await page.getByRole('button', { name: 'Remove item 2' }).press('Enter');
  await expectOrder(page, ['First', 'Third']);
  await expect(item(page, 2).getByLabel('Description')).toBeFocused();
  await expect(page.locator('.cdk-live-announcer-element')).toHaveText('Item 2 removed');

  // Back over the button that moves the focused item.
  await page.keyboard.press('Shift+Tab');
  await page.keyboard.press('Shift+Tab');
  await expect(page.getByRole('button', { name: 'Undo removing item 2' })).toBeFocused();
  await page.keyboard.press('Enter');
  await expectOrder(page, ['First', 'Second', 'Third']);
  await expect(item(page, 2).getByLabel('Description')).toBeFocused();
});

test('moves an item by dragging', async ({ page }) => {
  await fillThreeItems(page);
  const top = page.getByRole('button', { name: 'Move item 1', exact: true });
  await top.scrollIntoViewIfNeeded();
  const [left, start] = await centerOf(top);
  const [, end] = await centerOf(item(page, 3));

  await page.mouse.move(left, start);
  await page.mouse.down();
  await page.mouse.move(left, start + 40, { steps: 5 });
  await page.mouse.move(left, end, { steps: 10 });
  await page.mouse.up();

  await expectOrder(page, ['Second', 'Third', 'First']);
  await expect(page.getByRole('menu')).toBeHidden();
});

test('finds a currency by its name', async ({ page }) => {
  await page.getByLabel('Unit cost').fill('1234.5');
  await currencyField(page).click();
  await page.keyboard.type('swiss');
  await expect(page.getByRole('listbox').getByRole('option')).toHaveText(['CHF - Swiss Franc']);
  await page.keyboard.press('Enter');

  await expect(currencyField(page)).toHaveValue('CHF - Swiss Franc');
  await expect(total(page, 'Invoice total')).toHaveText('1,234.50 CHF');
});

test('keeps the currency when Enter is pressed without a search', async ({ page }) => {
  await currencyField(page).click();
  await expect(page.getByRole('listbox')).toBeVisible();
  await page.keyboard.press('Enter');
  await page.keyboard.press('Tab');

  await expect(currencyField(page)).toHaveValue('USD - US Dollar');
});

test('says when a search leaves the currency as it was', async ({ page }) => {
  await currencyField(page).click();
  await page.keyboard.type('pound');
  await page.keyboard.press('Tab');

  await expect(currencyField(page)).toHaveValue('USD - US Dollar');
  await expect(currencyField(page)).toHaveAccessibleDescription(/^No currency chosen for “pound”/);
});

test('chooses, replaces and removes a logo', async ({ page }) => {
  const chooser = page.waitForEvent('filechooser');
  await page.getByRole('button', { name: 'Choose logo' }).click();
  const fileChooser = await chooser;
  await fileChooser.setFiles({ name: 'logo.png', mimeType: 'image/png', buffer: pixel });
  await expect(page.getByRole('img', { name: 'Chosen logo' })).toBeVisible();

  await page
    .getByLabel('Logo file')
    .setInputFiles({ name: 'logo.svg', mimeType: 'image/svg+xml', buffer: Buffer.from('<svg/>') });
  await expect(page.getByRole('alert')).toHaveText('logo.svg: Must be a PNG or JPEG image');
  await expect(page.getByRole('button', { name: 'Replace logo' })).toBeVisible();

  await page.getByRole('button', { name: 'Remove logo' }).click();
  await expect(page.getByText('No logo')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Choose logo' })).toBeFocused();
});

test('shows an error at its field, and a discount above the subtotal although other fields are wrong', async ({
  page,
}) => {
  await fillItem(item(page, 1), 'Widget', '100', '1');
  await page.getByLabel('Tax rate').fill('ten');
  await page.getByLabel('Discount').fill('100.01');
  await page.getByLabel('Discount').blur();

  await expect(page.getByLabel('Tax rate')).toHaveAccessibleDescription(/Must be a number such as 1249\.50/);
  await expect(page.getByLabel('Discount')).toHaveAccessibleDescription(/not be larger than the subtotal, .* 100\.00/);
  await expect(page.getByText('Not final')).toBeVisible();

  await page.getByRole('button', { name: 'Go to the first' }).click();
  await expect(page.getByLabel('Discount')).toBeFocused();
});

test.describe('in a browser of another language', () => {
  test.use({ locale: 'hu-HU' });

  test('names the month in English while a date is typed, also to screen readers', async ({ page }) => {
    const dueDate = page.getByLabel('Due date');
    await dueDate.fill('2027-02-11');
    await expect(dueDate).toHaveAccessibleDescription('Prints as 11/02/2027 (11 February 2027)');

    // One part of the date changes, and the focus stays.
    await dueDate.press('ArrowUp');
    await expect(dueDate).not.toHaveValue('2027-02-11');
    await expect(dueDate).toBeFocused();
    await expect(dueDate).not.toHaveAccessibleDescription(/11 February 2027/);
    await expect(dueDate).toHaveAccessibleDescription(/^Prints as .+ \(\d+ (?:February|March) \d+\)$/);
  });
});

test('warns about a due date before the date of issue, and still prints', async ({ page }) => {
  await page.getByLabel('Due date').fill('2026-02-11');

  await expect(page.getByLabel('Due date')).toHaveAccessibleDescription(
    /^Before the date of issue\. .+ Prints as 11\/02\/2026 \(11 February 2026\)$/,
  );
  await expect(page.getByRole('button', { name: 'Print or save as PDF' })).toBeVisible();
});

test('shows the hint directly below its field, also with a warning', async ({ page }) => {
  await page.getByLabel('Due date').fill('2026-02-11');

  for (const [label, text] of [
    ['Date of issue', /^Prints as 27/],
    ['Due date', /Before the date of issue/],
  ] as const) {
    const field = await page.getByLabel(label).boundingBox();
    const hint = await page.getByText(text).first().boundingBox();
    expect((hint?.y ?? Infinity) - (field?.y ?? 0) - (field?.height ?? 0)).toBeLessThan(28);
  }
});

test('does not describe the old date while a part of the new one is missing', async ({ page }) => {
  const dueDate = page.getByLabel('Due date');
  await dueDate.fill('2026-02-11');
  await expect(dueDate).toHaveAccessibleDescription(/11 February 2026/);

  await dueDate.press('Backspace');
  await expect(dueDate).toBeFocused();
  await expect(dueDate).not.toHaveAccessibleDescription(/February|Before the date/);

  await dueDate.fill('2027-02-11');
  await expect(dueDate).toHaveAccessibleDescription('Prints as 11/02/2027 (11 February 2027)');
});

test('says when a date does not exist', async ({ page }) => {
  await page.getByLabel('Due date').click();
  await page.getByLabel('Due date').press('Backspace');
  await page.getByLabel('Due date').blur();

  await expect(page.getByLabel('Due date')).toHaveAccessibleDescription('Must be an existing date');
});

test('warns about an important field that was left empty, and leads to the others', async ({ page }) => {
  await page.getByLabel('Invoice number').focus();
  await page.keyboard.press('Tab');
  await expect(page.getByLabel('Invoice number')).toHaveAccessibleDescription(/^Empty\. You can continue/);
  await expect(page.getByLabel('Invoice number')).toHaveAttribute('aria-invalid', 'false');

  const openPoints = page.getByRole('region', { name: 'Before you send it' });
  await expect(openPoints.getByRole('listitem')).toHaveText([
    'Invoice number',
    'From',
    'Billed to',
    'Bank account details',
    'Items',
  ]);
  await openPoints.getByRole('button', { name: 'Billed to' }).click();
  await expect(page.getByLabel('Billed to')).toBeFocused();
});

for (const colorScheme of ['light', 'dark'] as const) {
  test(`has no accessibility violation in the ${colorScheme} colours, with items, errors and a menu`, async ({
    page,
  }) => {
    await page.emulateMedia({ colorScheme });
    await fillThreeItems(page);
    await page.getByLabel('Due date').fill('2026-02-11');
    await page.getByLabel('Billed to').focus();
    await page.getByLabel('Shipping').fill('-1');
    await page.getByLabel('Shipping').blur();
    await expect(page.getByText('1 value needs correction.')).toBeVisible();
    const form = await new AxeBuilder({ page }).analyze();
    expect(form.violations).toStrictEqual([]);

    await page.getByRole('button', { name: 'Move item 2', exact: true }).click();
    await expect(page.getByRole('menu')).toBeVisible();
    const menu = await new AxeBuilder({ page }).include('[role="menu"]').analyze();
    expect(menu.violations).toStrictEqual([]);
  });
}

test('opens a box for several lines in its full height', async ({ page }) => {
  const height = await page.getByLabel('Billed to').evaluate((box) => box.clientHeight);

  expect(height).toBeGreaterThanOrEqual(72);
});

test('fits a narrow phone with long texts and amounts', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 568 });
  await fillItem(item(page, 1), 'W'.repeat(80), '999999999999.999999', '999999999.999999');
  await expect(total(page, 'Subtotal')).toHaveText('$ 999,999,999,999,998,999,000.00');
  await page
    .getByLabel('Logo file')
    .setInputFiles({ name: `${'w'.repeat(120)}.svg`, mimeType: 'image/svg+xml', buffer: Buffer.from('<svg/>') });
  await expect(page.getByRole('alert')).toBeVisible();

  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

  expect(overflow).toBeLessThanOrEqual(0);
});
