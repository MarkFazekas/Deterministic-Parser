import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { readFileSync, writeFileSync } from 'node:fs';

import { expect, test } from '@playwright/test';

import { builtProgram } from './cli.ts';
import { type PageSummary, readPdf } from './read-pdf.ts';
import { findSamples } from './samples.ts';

/** Leaves out the fonts, which differ from the committed ones where the original is installed. */
async function readPages(file: string): Promise<Omit<PageSummary, 'fonts'>[]> {
  const pages = await readPdf(file);
  return pages.map(({ size, lines }) => ({ size, lines }));
}

test('the server makes the PDF of every sample with the text, pages and paper size of the CLI', async ({}, testInfo) => {
  test.slow();
  const server = spawn(process.execPath, [builtProgram, 'serve', '--port', '0'], {
    stdio: ['ignore', 'pipe', 'inherit'],
  });
  const [output] = (await once(server.stdout, 'data')) as [Buffer];
  const address = /http:\S+/.exec(output.toString())?.[0] ?? '';
  const file = testInfo.outputPath('served.pdf');

  for (const { name, input, pdf } of findSamples()) {
    const response = await fetch(`${address}/pdf`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Origin: 'https://markfazekas.github.io' },
      body: readFileSync(input),
    });
    writeFileSync(file, new Uint8Array(await response.arrayBuffer()));
    expect.soft(await readPages(file), name).toEqual(await readPages(pdf));
  }

  server.kill('SIGTERM');
  expect(await once(server, 'exit')).toEqual([0, null]);
});
