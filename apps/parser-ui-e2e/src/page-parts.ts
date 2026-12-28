import type { Locator, Page } from '@playwright/test';

/** The field for the address of the server. */
export function addressField(page: Page): Locator {
  return page.getByLabel('Address of your parser server');
}

/** What the page says about the server. */
export function serverStatus(page: Page): Locator {
  return page.getByRole('region', { name: 'Your server' }).getByRole('status');
}

/** Opens the page and enters the address of a server with the keyboard. */
export async function connect(page: Page, address: string): Promise<void> {
  await page.goto('./');
  await addressField(page).fill(address);
  await page.keyboard.press('Enter');
}
