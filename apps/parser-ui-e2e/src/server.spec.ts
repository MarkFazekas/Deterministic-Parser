import { AxeBuilder } from '@axe-core/playwright';

import { addressField, connect, serverStatus } from './page-parts';
import { findStoredData } from './privacy';
import { expect, test } from './test';

test('checks an entered address at once, and again after a reload, until the user removes it', async ({
  page,
  service,
}) => {
  await connect(page, service.address);
  await expect(serverStatus(page)).toHaveText('Connected.');
  expect(await findStoredData(page)).toStrictEqual([`local storage: parser-server = ${service.address}`]);

  await page.reload();
  await expect(addressField(page)).toHaveValue(service.address);
  await expect(serverStatus(page)).toHaveText('Connected.');

  await page.getByRole('button', { name: 'Remove' }).press('Enter');
  await expect(serverStatus(page)).toBeEmpty();
  await expect(addressField(page)).toBeFocused();
  expect(await findStoredData(page)).toStrictEqual([]);
});

test('contacts nothing without an address, and says where a PDF goes', async ({ baseURL, page }) => {
  const requests: string[] = [];
  page.on('request', (request) => {
    requests.push(request.url());
  });
  await page.goto('./');

  await expect(page.getByRole('main')).toContainText('sent to the server that you enter');
  expect(requests.filter((url) => !url.startsWith(String(baseURL)))).toStrictEqual([]);
});

test('says that a stopped server cannot be reached, and finds a changed address', async ({
  page,
  preparedService,
  service,
}) => {
  await preparedService.stop();
  await connect(page, preparedService.address);
  await expect(serverStatus(page)).toHaveText(/^This server cannot be reached\./);
  const { violations } = await new AxeBuilder({ page }).analyze();
  expect(violations).toStrictEqual([]);

  await addressField(page).fill(service.address);
  await page.getByRole('button', { name: 'Connect' }).press('Enter');
  await expect(serverStatus(page)).toHaveText('Connected.');
});
