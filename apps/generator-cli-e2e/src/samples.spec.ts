import { expect, test } from '@playwright/test';

import { runCli } from './cli.ts';
import { drawPdf, readPdf } from './read-pdf.ts';
import { findSamples, pageImage } from './samples.ts';

const samples = findSamples();

test('every template has a sample pair', () => {
  const templates = runCli(['list']).trimEnd().split('\n');
  const templatesWithSample = samples.map(({ name }) => name.replace(/\/samples\/.*/, ''));

  expect(new Set(templatesWithSample)).toEqual(new Set(templates));
});

for (const sample of samples) {
  const { name, input, pdf } = sample;

  test(`${name} has the committed text, pages, paper size, fonts and look`, async ({}, testInfo) => {
    const newPdf = testInfo.outputPath('output.pdf');
    runCli(['render', input, newPdf]);

    expect(await readPdf(newPdf)).toEqual(await readPdf(pdf));
    const images = await drawPdf(newPdf);
    for (const [index, image] of images.entries()) {
      expect.soft(image).toMatchSnapshot(pageImage(sample, index));
    }
  });
}
