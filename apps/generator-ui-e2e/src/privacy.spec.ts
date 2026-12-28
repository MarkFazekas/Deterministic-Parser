import { expect, test } from '@playwright/test';

import { blockForeignRequests, findStoredData } from './privacy';

// The guard behind every other test must notice what it is there for.

test('a request to another origin is noticed', async ({ baseURL, context, page }) => {
  const blocked = await blockForeignRequests(context, [String(baseURL)]);
  await page.goto('./');

  await page.evaluate(async () => {
    const image = new Image();
    image.src = 'https://image.example.com/pixel.png';
    const socket = new WebSocket('wss://socket.example.com/');
    socket.close();
    navigator.sendBeacon('https://beacon.example.com/');
    await Promise.allSettled([fetch('https://fetch.example.com/')]);
  });

  await expect
    .poll(() => new Set(blocked))
    .toStrictEqual(
      new Set([
        'https://beacon.example.com/',
        'https://fetch.example.com/',
        'https://image.example.com/pixel.png',
        'wss://socket.example.com/',
      ]),
    );
});

test('everything left in the browser is noticed', async ({ context, page }) => {
  await page.goto('./');
  await context.addCookies([{ name: 'cookie', value: '1', url: page.url() }]);

  await page.evaluate(async () => {
    localStorage.setItem('local', '1');
    sessionStorage.setItem('session', '1');
    await caches.open('cache');
    const directory = await navigator.storage.getDirectory();
    await directory.getFileHandle('file', { create: true });
    await new Promise((resolve) => {
      indexedDB.open('database').addEventListener('success', resolve);
    });
  });

  expect(await findStoredData(page)).toStrictEqual([
    'cookie: cookie',
    'local storage: local',
    'session storage: session',
    'IndexedDB: database',
    'cache: cache',
    'private file: file',
  ]);
});
