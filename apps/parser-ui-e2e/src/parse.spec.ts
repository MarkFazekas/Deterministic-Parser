import { AxeBuilder } from '@axe-core/playwright';

import { makePdf } from './made-pdf';
import { addressField, choosePdf, connect, downloadJson, dropFiles, outcome, serverStatus } from './page-parts';
import { expect, test } from './test';

/** Text that the prepared answers hold as data, and the page must not show. */
const data = '10.50';

/** What the service answers without a page in between. */
async function parseDirectly(address: string, pdf: Buffer | string): Promise<string> {
  const headers = { 'Content-Type': 'application/pdf' };
  const response = await fetch(`${address}/parse`, { method: 'POST', headers, body: new Uint8Array(Buffer.from(pdf)) });
  return response.text();
}

for (const { name, pdf, message } of [
  { name: 'an unknown layout', pdf: makePdf('Hello'), message: /Unknown layout.*No schema recognises/ },
  { name: 'no readable text', pdf: makePdf(''), message: /No readable text.*OCR/ },
  { name: 'a file that is no PDF', pdf: 'no PDF', message: /Unreadable file.*The file is not a PDF\./ },
]) {
  test(`shows ${name} and downloads the answer of the service`, async ({ page, service }) => {
    await connect(page, service.address);
    await expect(serverStatus(page)).toHaveText('Connected.');
    await choosePdf(page, 'march.pdf', pdf);

    await expect(outcome(page)).toHaveText(message);
    await expect(outcome(page)).toContainText('march.pdf');
    const { violations } = await new AxeBuilder({ page }).analyze();
    expect(violations).toStrictEqual([]);
    const file = await downloadJson(page);
    expect(file.name).toBe('march.json');
    expect(file.text).toBe(await parseDirectly(service.address, pdf));
  });
}

for (const { status, message, schemas } of [
  { status: 'complete', message: /Success/, schemas: 1 },
  { status: 'incomplete', message: /Incomplete.*best match/, schemas: 1 },
  { status: 'ambiguous', message: /Ambiguous.*none of them is chosen/, schemas: 2 },
]) {
  test(`shows the schema and version of the status "${status}", but no data`, async ({ page, preparedService }) => {
    await connect(page, preparedService.address);
    await expect(serverStatus(page)).toHaveText('Connected.');
    await choosePdf(page, 'march.pdf', status);

    await expect(outcome(page)).toHaveText(message);
    await expect(outcome(page).getByText('invoice / made, version 0001')).toHaveCount(schemas);
    await expect(page.locator('body')).not.toContainText(data);
    const { violations } = await new AxeBuilder({ page }).analyze();
    expect(violations).toStrictEqual([]);
    const file = await downloadJson(page);
    expect(file.text).toContain(data);
    expect(file.text).toBe(await parseDirectly(preparedService.address, status));
  });
}

test('parses a PDF that is dropped anywhere on the page, and refuses several', async ({ page, service }) => {
  await connect(page, service.address);
  await expect(serverStatus(page)).toHaveText('Connected.');

  await dropFiles(page, page.getByRole('heading', { level: 1 }), 'one.pdf', 'two.pdf');
  await expect(outcome(page)).toHaveText(/one PDF at a time/);

  await dropFiles(page, page.locator('body'), 'dropped.pdf');
  await expect(outcome(page)).toHaveText(/dropped\.pdf.*Unreadable file/);
});

test('sends nothing without a server', async ({ page }) => {
  await page.goto('./');
  await choosePdf(page, 'march.pdf', makePdf('Hello'));

  await expect(outcome(page)).toHaveText(/Not parsed.*Enter the address of your server first\. Nothing was sent\./);
  await expect(page.getByRole('button', { name: 'Download the JSON' })).toBeHidden();
});

test('shows and downloads the answer for a PDF over the size limit', async ({ page, service }) => {
  await connect(page, service.address);
  await expect(serverStatus(page)).toHaveText('Connected.');
  await choosePdf(page, 'large.pdf', Buffer.alloc(11 * 1024 * 1024, ' '));

  await expect(outcome(page)).toHaveText(/Unreadable file.*larger than the limit/);
  const file = await downloadJson(page);
  expect(JSON.parse(file.text)).toMatchObject({ status: 'unreadable_file', reason: 'too_large' });
});

test('says that the server failed', async ({ page, preparedService }) => {
  await connect(page, preparedService.address);
  await expect(serverStatus(page)).toHaveText('Connected.');
  await choosePdf(page, 'march.pdf', 'makes the prepared parser fail');

  await expect(outcome(page)).toHaveText(/Not parsed.*The service failed/);
  await expect(serverStatus(page)).toHaveText('Connected.');
});

test('says that the server disappeared, and works again when it is back', async ({
  page,
  preparedService,
  service,
}) => {
  await connect(page, preparedService.address);
  await expect(serverStatus(page)).toHaveText('Connected.');
  await choosePdf(page, 'march.pdf', 'complete');
  await expect(outcome(page)).toHaveText(/Success/);
  await preparedService.stop();
  await choosePdf(page, 'april.pdf', 'complete');

  await expect(outcome(page)).toHaveText(/april\.pdf.*Not parsed.*The server did not answer/);
  await expect(serverStatus(page)).toHaveText(/^This server cannot be reached\./);
  await expect(page.getByRole('button', { name: 'Download the JSON' })).toBeHidden();
  const { violations } = await new AxeBuilder({ page }).analyze();
  expect(violations).toStrictEqual([]);

  // Stands in for the same server, started again.
  await page.route(`${preparedService.address}/**`, async (route) => {
    const url = new URL(new URL(route.request().url()).pathname, service.address).href;
    await route.fulfill({ response: await route.fetch({ url }) });
  });
  await choosePdf(page, 'april.pdf', makePdf('Hello'));
  await expect(outcome(page)).toHaveText(/Unknown layout/);
  await expect(serverStatus(page)).toHaveText('Connected.');
});

test('shows which control has the focus', async ({ page, preparedService }) => {
  await connect(page, preparedService.address);
  await expect(serverStatus(page)).toHaveText('Connected.');
  await choosePdf(page, 'march.pdf', 'complete');
  await expect(outcome(page)).toHaveText(/Success/);
  await addressField(page).focus();

  for (const control of [
    addressField(page),
    ...['Connect', 'Remove', 'Choose a PDF', 'Download the JSON'].map((name) => page.getByRole('button', { name })),
  ]) {
    await expect(control).toBeFocused();
    await expect(control).toHaveCSS('outline-style', 'solid');
    await expect(control).toHaveCSS('outline-width', '3px');
    await page.keyboard.press('Tab');
  }
});

test('fits a narrow phone', async ({ page, preparedService }) => {
  await page.setViewportSize({ width: 320, height: 568 });
  await connect(page, preparedService.address);
  await expect(serverStatus(page)).toHaveText('Connected.');
  await choosePdf(page, `${'long'.repeat(20)}.pdf`, 'ambiguous');
  await expect(outcome(page)).toHaveText(/Ambiguous/);

  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  expect(overflow).toBeLessThanOrEqual(0);
});
