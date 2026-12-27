import { existsSync, globSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import { runCli } from './cli.ts';
import { drawPdf, type PageSummary, readPdf } from './read-pdf.ts';
import { findSamples, pageImage, type SamplePair, templatesFolder } from './samples.ts';

for (const sample of findSamples()) {
  // One after the other, so that the report keeps its order.
  process.stdout.write(`${sample.name}: ${await makePdf(sample)}\n`);
  await makeImages(sample);
}

/** Makes the PDF of a sample again, keeps the old file when only its date would change, and says what changed. */
async function makePdf({ input, pdf }: SamplePair): Promise<string> {
  if (!existsSync(pdf)) {
    runCli(['render', input, pdf]);
    return 'new';
  }
  const oldBytes = readFileSync(pdf);
  const oldPages = await readPdf(pdf);
  runCli(['render', input, pdf]);
  if (withoutDates(oldBytes) === withoutDates(readFileSync(pdf))) {
    writeFileSync(pdf, oldBytes);
    return 'unchanged';
  }
  return `CHANGED: ${changedParts(oldPages, await readPdf(pdf)).join(', ') || 'layout only'}`;
}

/** Stores an image of each page and removes those of pages that no longer exist. */
async function makeImages(sample: SamplePair): Promise<void> {
  const folder = path.dirname(sample.pdf);
  const oldImages = globSync('page-*.png', { cwd: folder });
  for (const oldImage of oldImages) {
    rmSync(path.join(folder, oldImage));
  }
  const images = await drawPdf(sample.pdf);
  for (const [index, image] of images.entries()) {
    writeFileSync(path.join(templatesFolder, ...pageImage(sample, index)), image);
  }
}

function changedParts(oldPages: readonly PageSummary[], newPages: readonly PageSummary[]): string[] {
  const parts: Record<string, (pages: readonly PageSummary[]) => unknown> = {
    text: (pages) => pages.flatMap(({ lines }) => lines),
    'page count': (pages) => pages.length,
    'paper size': (pages) => [...new Set(pages.map(({ size }) => size.join(' x ')))],
    fonts: (pages) =>
      [...new Set(pages.flatMap(({ fonts }) => fonts))].toSorted((left, right) => left.localeCompare(right)),
  };
  return Object.entries(parts)
    .filter(([, read]) => JSON.stringify(read(oldPages)) !== JSON.stringify(read(newPages)))
    .map(([name]) => name);
}

function withoutDates(pdf: Buffer): string {
  return pdf.toString('latin1').replaceAll(/\/(?:CreationDate|ModDate) \(.*?\)/g, '');
}
