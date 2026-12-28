import { writeFileSync } from 'node:fs';
import path from 'node:path';

import { chromium, expect, test } from '@playwright/test';

import { runCli } from './cli.ts';
import { readPdf } from './read-pdf.ts';
import { findSamples } from './samples.ts';

/** PDF.js brings Liberation Sans, which Linux offers for Arial. */
const fontFolder = path.join(import.meta.dirname, '../../../node_modules/pdfjs-dist/standard_fonts');

const wiseWeb = findSamples().find(({ name }) => name === 'invoice/wise-web/0001/samples/standard');

async function readFonts(pdf: string): Promise<string[]> {
  const pages = await readPdf(pdf);
  return pages.flatMap(({ fonts }) => fonts);
}

// Windows and macOS have the real Arial, so there the comparison of the sample pairs covers this.
if (process.platform === 'linux') {
  test('an installed substitute for Arial gets into the HTML document but never into a PDF', async ({}, testInfo) => {
    const input = wiseWeb?.input ?? '';
    const fontConfig = testInfo.outputPath('fonts.conf');
    writeFileSync(
      fontConfig,
      `<fontconfig><dir>${fontFolder}</dir><cachedir>${testInfo.outputPath('cache')}</cachedir></fontconfig>`,
    );
    const environment = { ...process.env, FONTCONFIG_FILE: fontConfig };

    const printed = testInfo.outputPath('printed.pdf');
    const browser = await chromium.launch({ env: environment });
    const page = await browser.newPage();
    await page.setContent(runCli(['fill', input], environment));
    await page.pdf({ path: printed });
    await browser.close();
    const rendered = testInfo.outputPath('rendered.pdf');
    runCli(['render', input, rendered], environment);
    const originals = testInfo.outputPath('originals.pdf');
    runCli(['render', input, originals, '--original-fonts'], environment);

    expect(await readFonts(printed)).toEqual(['LiberationSans', 'LiberationSans-Bold']);
    expect(await readFonts(rendered)).toEqual(['Arimo-Bold', 'Arimo-Regular']);
    // The substitute has another name of its own, so it does not count as an installed Arial.
    expect(await readFonts(originals)).toEqual(['Arimo-Bold', 'Arimo-Regular']);
  });
}

// cspell:ignore cachedir fontconfig -- names of the Linux font configuration
