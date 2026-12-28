import { expect, test } from '@playwright/test';

import { compareFonts } from './compare-fonts.ts';
import { findOriginalFontSamples } from './samples.ts';

// Only reads the committed files, because Arial is not free and so not on every machine.
for (const { name, pdf, originalPdf } of findOriginalFontSamples()) {
  test(`${name} has a PDF with the original Arial and the same text`, async () => {
    const { hasSameText, fonts, expectedFonts } = await compareFonts(originalPdf, pdf);

    expect(hasSameText).toBe(true);
    expect(fonts).toEqual(expectedFonts);
    expect(fonts).toContain('ArialMT');
  });
}
