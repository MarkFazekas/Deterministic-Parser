import { once } from 'node:events';
import { mkdtempSync, readdirSync, rmSync } from 'node:fs';
import { type AddressInfo, createServer } from 'node:net';
import { tmpdir } from 'node:os';
import path from 'node:path';

import { describe, expect, it, onTestFinished, vi } from 'vitest';

import { renderPdf } from '../index';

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

/** Starts a local server, passes its address on and counts the connections to it. */
async function countConnections(use: (address: string) => Promise<unknown>): Promise<number> {
  let connections = 0;
  const server = createServer((socket) => {
    connections += 1;
    socket.destroy();
  });
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  await use(`http://127.0.0.1:${String((server.address() as AddressInfo).port)}`);
  server.close();
  return connections;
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
    const connections = await countConnections((address) =>
      renderPdf(`
        <link rel="preconnect" href="${address}">
        <link rel="stylesheet" href="${address}/style">
        <style>@import "${address}/import"; body { background: url("${address}/background"); }</style>
        <img src="${address}/image"><iframe src="${address}/frame"></iframe>
      `),
    );

    expect(connections).toBe(0);
  });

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
