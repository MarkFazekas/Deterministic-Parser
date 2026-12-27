import { existsSync, readFileSync, writeFileSync } from 'node:fs';

import { runCli } from './cli.ts';
import { findSamples, type SamplePair } from './samples.ts';

for (const sample of findSamples()) {
  makePdf(sample);
}

/** Makes the PDF of a sample again, and keeps the old file when only its date would change. */
function makePdf({ input, pdf }: SamplePair): void {
  const old = existsSync(pdf) ? readFileSync(pdf) : undefined;
  runCli('render', input, pdf);
  if (old !== undefined && withoutDates(old) === withoutDates(readFileSync(pdf))) {
    writeFileSync(pdf, old);
  }
}

function withoutDates(pdf: Buffer): string {
  return pdf.toString('latin1').replaceAll(/\/(?:CreationDate|ModDate) \(.*?\)/g, '');
}
