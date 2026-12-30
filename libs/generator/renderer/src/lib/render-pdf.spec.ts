import { once } from 'node:events';
import { mkdtempSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { type AddressInfo, createServer } from 'node:net';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

import { describe, expect, it, onTestFinished, vi } from 'vitest';

import { renderPdf } from '../index';
import { launchBrowser } from './launch-browser';

const svgFile = {
  name: 'image.svg',
  type: 'image/svg+xml',
  text: '<svg xmlns="http://www.w3.org/2000/svg" width="300" height="300"><circle r="200"/></svg>',
};
const cssFile = { name: 'style.css', type: 'text/css', text: 'p { font-size: 100px; }' };
const htmlFile = { name: 'page.html', type: 'text/html', text: '<p>Secret</p>' };

/** Creates the folder in which the browser keeps its profile while it runs. */
function useTemporaryFolder(): string {
  const folder = mkdtempSync(path.join(tmpdir(), 'generator-renderer-'));
  vi.stubEnv('TMPDIR', folder);
  onTestFinished(() => {
    vi.unstubAllEnvs();
    rmSync(folder, { recursive: true });
  });
  return folder;
}

/** Starts a local server, passes its port on and counts the connections to it. */
async function countConnections(use: (port: number) => Promise<unknown>): Promise<number> {
  let connections = 0;
  const server = createServer((socket) => {
    connections += 1;
    socket.destroy();
  });
  // On all addresses of this machine, in IPv4 and IPv6.
  server.listen(0);
  await once(server, 'listening');
  await use((server.address() as AddressInfo).port);
  server.close();
  return connections;
}

/** Makes a document that asks for something at each address in several ways that need no script. */
function askFor(addresses: readonly string[]): string {
  return addresses
    .map(
      (address) => `
        <link rel="preconnect" href="${address}">
        <link rel="stylesheet" href="${address}/style">
        <style>@import "${address}/import"; body { background: url("${address}/background"); }</style>
        <img src="${address}/image"><iframe src="${address}/frame"></iframe>`,
    )
    .join('');
}

/** Makes a PDF without the times at which it was made, so that two of them can be compared. */
async function renderWithoutTimes(html: string): Promise<string> {
  const pdf = await renderPdf(html);
  return Buffer.from(pdf)
    .toString('latin1')
    .replaceAll(/\(D:[^)]*\)/g, '()');
}

describe('renderPdf', () => {
  it('makes a PDF and leaves no file behind', async () => {
    const folder = useTemporaryFolder();
    const pdf = await renderPdf('<p>Text</p>');

    expect(Buffer.from(pdf).toString('latin1')).toMatch(/^%PDF-/);
    expect(readdirSync(folder)).toStrictEqual([]);
  });

  it('runs no script', async () => {
    await expect(renderPdf('<script>for (;;);</script>', { timeLimit: 10_000 })).resolves.toBeDefined();
  });

  it('loads nothing from the network', async () => {
    const connections = await countConnections((port) => renderPdf(askFor([`http://127.0.0.1:${String(port)}`])));

    expect(connections).toBe(0);
  });

  it('reaches no address of this machine even without the offline mode', async () => {
    const hosts = ['127.0.0.1', '[::1]', '0.0.0.0', 'localhost'];
    const connections = await countConnections(async (port) => {
      const browser = await launchBrowser(30_000);
      onTestFinished(() => browser.close());
      const page = await browser.newPage({ javaScriptEnabled: false });
      await page.setContent(askFor(hosts.map((host) => `http://${host}:${String(port)}`)));
    });

    expect(connections).toBe(0);
  });

  it.each([
    { name: 'an image', file: svgFile, use: (address: string) => `<img src="${address}">` },
    { name: 'a stylesheet', file: cssFile, use: (address: string) => `<link rel="stylesheet" href="${address}">` },
    { name: 'an import', file: cssFile, use: (address: string) => `<style>@import "${address}";</style>` },
    { name: 'a frame', file: htmlFile, use: (address: string) => `<iframe src="${address}"></iframe>` },
  ])(
    'does not read a local file as $name',
    async ({ file, use }) => {
      const folder = useTemporaryFolder();
      const present = path.join(folder, file.name);
      const missing = path.join(folder, 'missing', file.name);
      writeFileSync(present, file.text);
      const render = (address: string): Promise<string> => renderWithoutTimes(`<p>Text</p>${use(address)}`);

      const pdf = await render(pathToFileURL(present).href);

      expect(pdf).toBe(await render(pathToFileURL(missing).href));
      // The same file shows when the document itself holds it.
      expect(pdf).not.toBe(await render(`data:${file.type},${encodeURIComponent(file.text)}`));
      // Each test starts three browsers, which takes longer on a busy machine.
    },
    30_000,
  );

  it('accepts a logo of 5 MB in Base64', async () => {
    const logo = Buffer.alloc(5 * 1024 * 1024).toString('base64');

    await expect(renderPdf(`<img src="data:image/png;base64,${logo}">`)).resolves.toBeDefined();
  });

  it('rejects a document that is too long', async () => {
    await expect(renderPdf('x'.repeat(20_000_001))).rejects.toThrow('The document is longer than 20000000 characters');
  });

  it('stops at the time limit and leaves no file behind', async () => {
    const folder = useTemporaryFolder();
    const endless = '<p>Text</p>'.repeat(1_000_000);

    await expect(renderPdf(endless, { timeLimit: 1000 })).rejects.toThrow('Making the PDF took longer than 1 s');
    expect(readdirSync(folder)).toStrictEqual([]);
  });
});
