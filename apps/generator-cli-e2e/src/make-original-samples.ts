import { renameSync, rmSync } from 'node:fs';

import { runCli } from './cli.ts';
import { compareFonts } from './compare-fonts.ts';
import { findOriginalFontSamples, type OriginalFontSample } from './samples.ts';

for (const sample of findOriginalFontSamples()) {
  process.stdout.write(`${sample.name}: ${await makePdf(sample)}\n`);
}

/** Makes the PDF with the original font, and keeps it only if it is what the tests expect. */
async function makePdf({ input, pdf, originalPdf }: OriginalFontSample): Promise<string> {
  const newPdf = originalPdf.replace(/\.pdf$/, '.new.pdf');
  runCli(['render', input, newPdf, '--original-fonts']);
  const { hasSameText, fonts, expectedFonts } = await compareFonts(newPdf, pdf);
  if (hasSameText && fonts.join(', ') === expectedFonts.join(', ')) {
    renameSync(newPdf, originalPdf);
    return `made with ${fonts.join(', ')}`;
  }
  rmSync(newPdf);
  process.exitCode = 1;
  return hasSameText
    ? `NOT MADE: has ${fonts.join(', ')} instead of ${expectedFonts.join(', ')}. Is Arial installed?`
    : 'NOT MADE: its text or its pages differ from output.pdf. Run `npm run samples` first.';
}
