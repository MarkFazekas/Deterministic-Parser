import { expect, test } from '@playwright/test';

import { runCli } from './cli.ts';
import { readPdf } from './read-pdf.ts';
import { findSamples } from './samples.ts';

const samples = findSamples();

test('every template has a sample pair', () => {
  const templates = runCli(['list']).trimEnd().split('\n');
  const templatesWithSample = samples.map(({ name }) => name.replace(/\/samples\/.*/, ''));

  expect(new Set(templatesWithSample)).toEqual(new Set(templates));
});

for (const { name, input, pdf } of samples) {
  test(`${name} has the committed text, pages, paper size and fonts`, async ({}, testInfo) => {
    const newPdf = testInfo.outputPath('output.pdf');
    runCli(['render', input, newPdf]);

    expect(await readPdf(newPdf)).toEqual(await readPdf(pdf));
  });
}
