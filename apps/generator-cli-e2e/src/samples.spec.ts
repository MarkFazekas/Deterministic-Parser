import { mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import { expect, test } from '@playwright/test';

import { runCli } from './cli.ts';
import { drawPdf, readPdf } from './read-pdf.ts';
import { findSamples } from './samples.ts';

const samples = findSamples();

test('every template has a sample pair', () => {
  const templates = runCli(['list']).trimEnd().split('\n');
  const templatesWithSample = samples.map(({ name }) => name.replace(/\/samples\/.*/, ''));

  expect(new Set(templatesWithSample)).toEqual(new Set(templates));
});

for (const { name, input, pdf } of samples) {
  test(`${name} has the committed text, pages, paper size, fonts and look`, async ({}, testInfo) => {
    const newPdf = testInfo.outputPath('output.pdf');
    runCli(['render', input, newPdf]);

    expect.soft(await readPdf(newPdf)).toEqual(await readPdf(pdf));
    const expectedImages = await drawPdf(pdf);
    const images = await drawPdf(newPdf);
    // A missing or an extra page already fails above.
    for (const [index, image] of images.slice(0, expectedImages.length).entries()) {
      const imageName = [...name.split('/'), `page-${String(index + 1)}.png`];
      const expectedFile = testInfo.snapshotPath(...imageName);
      mkdirSync(path.dirname(expectedFile), { recursive: true });
      writeFileSync(expectedFile, expectedImages[index] ?? '');
      expect.soft(image).toMatchSnapshot(imageName);
    }
  });
}
