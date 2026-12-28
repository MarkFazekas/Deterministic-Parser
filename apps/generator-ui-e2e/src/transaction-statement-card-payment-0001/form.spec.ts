import { readFileSync } from 'node:fs';

import { AxeBuilder } from '@axe-core/playwright';
import type { Locator, Page } from '@playwright/test';

import { leaveDialog, loadFile, saveFile } from '../document-files';
import { chooseCurrency, currencyField } from '../form-parts';
import { localUi } from '../local-ui';
import { listSamples } from '../samples';
import { expect, test } from '../test';

// What only this page has. The tests of Wise Web cover the fields and the shell, which all pages share.

// Without animations, which would leave colours and positions half way.
test.use({ baseURL: localUi, timezoneId: 'Pacific/Auckland', contextOptions: { reducedMotion: 'reduce' } });

test.beforeEach(async ({ page }) => {
  // Still the day before in UTC.
  await page.clock.setFixedTime(new Date('2026-12-27T09:00:00+13:00'));
  await page.goto('./');
  await page.getByRole('link', { name: 'Card Payment / 0001' }).press('Enter');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Card Payment statement');
});

function contact(page: Page, position: number): Locator {
  return page.getByRole('group', { name: `Contact ${String(position)}`, exact: true });
}

function openPoints(page: Page): Locator {
  return page.getByRole('region', { name: 'Before you make the PDF' });
}

test('starts with today and US dollar, asks for the rest, and lets an untouched form go', async ({ page }) => {
  for (const label of ['Statement date', 'Value date']) {
    await expect(page.getByLabel(label)).toHaveValue('2026-12-27');
    await expect(page.getByLabel(label)).toHaveAccessibleDescription('Prints as Dec 27, 2026 (27 December 2026)');
  }
  await expect(currencyField(page)).toHaveValue('USD - US Dollar');
  await expect(openPoints(page).getByRole('listitem')).toHaveText([
    'Bank name',
    'Amount',
    'Account holder',
    'IBAN or account number',
    'Merchant',
  ]);
  await expect(page.getByText(/needs? correction/)).toBeHidden();

  await page.getByRole('link', { name: 'Document Generator' }).click();
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Choose a template');
});

test('leads to an empty required field instead of printing', async ({ page }) => {
  await page.getByRole('button', { name: 'Correct 2 values to print' }).click();
  await expect(page.getByLabel('Bank name')).toBeFocused();
  await page.keyboard.press('Tab');
  await expect(page.getByLabel('Bank name')).toHaveAccessibleDescription('Must not be empty');

  await page.getByLabel('Bank name').fill('Example Bank');
  await page.getByLabel('Amount').fill('1234,5');
  await expect(page.getByLabel('Amount')).toHaveAccessibleDescription('Prints as 1,234.50 USD');
  await expect(page.getByRole('button', { name: 'Print or save as PDF' })).toBeVisible();
});

test('makes and saves a statement with the keyboard alone', async ({ page }) => {
  await page.getByLabel('Bank name').focus();
  await page.keyboard.type('Example Bank');
  // A date takes one Tab for each of its parts, so the way starts again below it.
  await page.getByLabel('Account holder').focus();
  for (const text of [
    'Alex Sample',
    '12 Sample Street',
    'Sample County',
    'gb21 test 0000 0012 3456 78',
    'TESTGB21',
    '00000012345678',
  ]) {
    await page.keyboard.type(text);
    await page.keyboard.press('Tab');
  }
  await page.getByLabel('Amount').focus();
  for (const text of ['19.99', 'Example Books', 'EXAMPLE BOOKS, Example Town, GBR', '400000 ****** 0002', 'A1B2C3']) {
    await page.keyboard.type(text);
    await page.keyboard.press('Tab');
  }
  await expect(page.getByRole('button', { name: 'Add contact' })).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(contact(page, 1).getByLabel('Title')).toBeFocused();
  await page.keyboard.type('Customer service');
  await page.keyboard.press('Tab');
  await page.keyboard.type('+00 555 0100');

  const { name, text } = await saveFile(page);

  expect(name).toBe('Example Bank USD Statement.json');
  expect(JSON.parse(text)).toStrictEqual({
    template: 'transaction-statement/card-payment/0001',
    currency: 'USD',
    bankName: 'Example Bank',
    generatedDate: '2026-12-27',
    accountHolder: 'Alex Sample',
    address: '12 Sample Street',
    county: 'Sample County',
    iban: 'GB21TEST00000012345678',
    bic: 'TESTGB21',
    accountNumber: '00000012345678',
    valueDate: '2026-12-27',
    merchant: 'Example Books',
    amount: '19.99',
    paidTo: 'EXAMPLE BOOKS, Example Town, GBR',
    cardNumber: '400000******0002',
    authorizationCode: 'A1B2C3',
    contacts: [{ title: 'Customer service', detail: '+00 555 0100' }],
  });
  await expect(openPoints(page)).toContainText('Every important field is filled in.');
});

test('explains a wrong IBAN and card number at their fields, and does not repeat the card number', async ({ page }) => {
  await page.getByLabel('IBAN').fill('GB22 TEST 0000 0012 3456 78');
  await page.getByLabel('Card number').fill('4000 0012 3456 0002');
  await page.getByLabel('Card number').blur();

  await expect(page.getByLabel('IBAN')).toHaveAccessibleDescription(/right check digits/);
  await expect(page.getByLabel('Card number')).toHaveAccessibleDescription(/a full card number is not accepted$/);
  await page.getByRole('button', { name: 'Save to a file' }).click();
  await expect(page.getByRole('alert').filter({ hasText: 'Not saved' }).getByRole('listitem')).toHaveText([
    'Bank name',
    'IBAN',
    'Amount',
    'Card number',
  ]);
  await expect(page.locator('body')).not.toContainText(/123456|1234 ?56/);

  await page.getByRole('link', { name: 'Document Generator' }).click();
  await expect(leaveDialog(page)).toBeVisible();
});

test('warns about a payment after the statement date, and still prints', async ({ page }) => {
  await page.getByLabel('Bank name').fill('Example Bank');
  await page.getByLabel('Amount').fill('5');
  await page.getByLabel('Value date').fill('2026-12-28');

  await expect(page.getByLabel('Value date')).toHaveAccessibleDescription(/^After the statement date\./);
  await expect(page.getByRole('button', { name: 'Print or save as PDF' })).toBeVisible();
});

test('adds and removes contacts with the keyboard, keeps the focus and tells screen readers', async ({ page }) => {
  const add = page.getByRole('button', { name: 'Add contact' });
  for (const [position, title] of [
    [1, 'Customer service'],
    [2, 'Visit a branch'],
  ] as const) {
    await add.press('Enter');
    await expect(contact(page, position).getByLabel('Title')).toBeFocused();
    await page.keyboard.type(title);
  }
  await expect(page.locator('.cdk-live-announcer-element')).toHaveText('Contact 2 added');

  await page.getByRole('button', { name: 'Remove contact 1' }).press('Enter');
  await expect(contact(page, 1).getByLabel('Title')).toBeFocused();
  await expect(contact(page, 1).getByLabel('Title')).toHaveValue('Visit a branch');
  await expect(page.locator('.cdk-live-announcer-element')).toHaveText('Contact 1 removed');

  await page.getByRole('button', { name: 'Remove contact 1' }).press('Enter');
  await expect(add).toBeFocused();
  await expect(contact(page, 1)).toBeHidden();
});

test('makes the PDF with one click when a render server runs', async ({ page, renderServer }) => {
  await page.goto('./');
  await page.getByLabel('Address of a render server').fill(renderServer.address);
  await page.keyboard.press('Enter');
  await expect(page.getByRole('status')).toHaveText(/^Connected\./);
  await loadFile(
    page,
    listSamples('transaction-statement/card-payment/0001').find((file) => file.includes('every')) ?? '',
  );

  const started = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Download the PDF' }).press('Enter');
  const download = await started;

  expect(download.suggestedFilename()).toBe('Example Bank USD Statement.pdf');
  expect(readFileSync(await download.path(), 'latin1')).toMatch(/^%PDF-/);
});

for (const colorScheme of ['light', 'dark'] as const) {
  test(`has no accessibility violation in the ${colorScheme} colours, with a contact, a warning and an error`, async ({
    page,
  }) => {
    await page.emulateMedia({ colorScheme });
    await page.getByLabel('Merchant').focus();
    await page.getByRole('button', { name: 'Add contact' }).click();
    await page.getByLabel('IBAN').fill('x');
    await page.getByLabel('IBAN').blur();
    await expect(page.getByText('1 value needs correction.')).toBeVisible();

    const { violations } = await new AxeBuilder({ page }).analyze();

    expect(violations).toStrictEqual([]);
  });
}

test('fits a narrow phone with long texts', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 568 });
  await chooseCurrency(page, 'KWD');
  await page.getByLabel('Amount').fill('999999999999.125');
  await page.getByLabel('Legal text').fill('W'.repeat(80));
  await page.getByRole('button', { name: 'Add contact' }).click();
  await page.getByLabel('Title').fill('W'.repeat(80));
  await expect(page.getByLabel('Amount')).toHaveAccessibleDescription('Prints as 999,999,999,999.125 KWD');

  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

  expect(overflow).toBeLessThanOrEqual(0);
});
