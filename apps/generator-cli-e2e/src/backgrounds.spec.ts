import { expect, test } from '@playwright/test';

import { runCli } from './cli.ts';
import { drawPdf } from './read-pdf.ts';
import { findSamples } from './samples.ts';

const samples = findSamples().filter(({ name }) => name.endsWith('/several-pages'));

for (const { name, input } of samples) {
  test(`${name} looks the same when the browser prints no backgrounds`, async ({ page }, testInfo) => {
    await page.setContent(runCli(['fill', input]));
    const [complete, reduced] = [testInfo.outputPath('complete.pdf'), testInfo.outputPath('reduced.pdf')];
    await page.pdf({ path: complete, preferCSSPageSize: true, printBackground: true });
    await page.pdf({ path: reduced, preferCSSPageSize: true, printBackground: false });

    const expected = await drawPdf(complete);
    const images = await drawPdf(reduced);

    expect(images.map((image, index) => expected[index]?.equals(image))).toEqual(expected.map(() => true));
  });
}
