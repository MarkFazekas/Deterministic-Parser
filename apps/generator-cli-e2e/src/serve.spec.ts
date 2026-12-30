import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { readFileSync, writeFileSync } from 'node:fs';

import { expect, test as base } from '@playwright/test';

import { builtProgram } from './cli.ts';
import { type PageSummary, readPdf } from './read-pdf.ts';
import { findSamples } from './samples.ts';

/** Gives each worker one server for all of its tests, and fails when the server does not stop properly. */
const test = base.extend<object, { serverAddress: string }>({
  serverAddress: [
    async ({}, use) => {
      const server = spawn(process.execPath, [builtProgram, 'serve', '--port', '0'], {
        stdio: ['ignore', 'pipe', 'inherit'],
      });
      const stopped = once(server, 'exit');
      const [output] = (await once(server.stdout, 'data')) as [Buffer];
      await use(/http:\S+/.exec(output.toString())?.[0] ?? '');
      server.kill('SIGTERM');
      expect(await stopped).toEqual([0, null]);
    },
    { scope: 'worker' },
  ],
});

/** Leaves out the fonts, which differ from the committed ones where the original is installed. */
async function readPages(file: string): Promise<Omit<PageSummary, 'fonts'>[]> {
  const pages = await readPdf(file);
  return pages.map(({ size, lines }) => ({ size, lines }));
}

for (const { name, input, pdf } of findSamples()) {
  test(`the server makes ${name} with the text, pages and paper size of the CLI`, async ({
    serverAddress,
  }, testInfo) => {
    const response = await fetch(`${serverAddress}/pdf`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Origin: 'https://markfazekas.github.io' },
      body: readFileSync(input),
    });
    expect(response.status).toBe(200);
    const file = testInfo.outputPath('served.pdf');
    writeFileSync(file, new Uint8Array(await response.arrayBuffer()));

    expect(await readPages(file)).toEqual(await readPages(pdf));
  });
}
