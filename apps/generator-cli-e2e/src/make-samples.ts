import { existsSync, readFileSync, writeFileSync } from 'node:fs';

import { runCli } from './cli.ts';
import { drawPdf, type PageSummary, readPdf, withoutDates } from './read-pdf.ts';
import { chooseSamples, findSamples, type SamplePair } from './samples.ts';

// A template or a version of it, or nothing for all of them.
const samples = chooseSamples(findSamples(), process.argv[2]);

for (const sample of samples) {
  // One after the other, so that the report keeps its order.
  process.stdout.write(`${sample.name}: ${await makePdf(sample)}\n`);
}

/** Makes the PDF of a sample again, keeps the old file when only its date would change, and says what changed. */
async function makePdf({ input, pdf }: SamplePair): Promise<string> {
  if (!existsSync(pdf)) {
    runCli(['render', input, pdf]);
    return 'new';
  }
  const oldBytes = readFileSync(pdf);
  const oldPages = await readPdf(pdf);
  const oldImages = await drawPdf(pdf);
  runCli(['render', input, pdf]);
  if (withoutDates(oldBytes) === withoutDates(readFileSync(pdf))) {
    writeFileSync(pdf, oldBytes);
    return 'unchanged';
  }
  const changes = [...changedParts(oldPages, await readPdf(pdf)), ...changedLook(oldImages, await drawPdf(pdf))];
  return `CHANGED: ${changes.join(', ') || 'nothing visible'}`;
}

/** Names the pages that look different; an added or removed page counts too. */
function changedLook(oldImages: readonly Buffer[], newImages: readonly Buffer[]): string[] {
  const pageCount = Math.max(oldImages.length, newImages.length);
  const pages = Array.from({ length: pageCount }, (_, index) => index).filter((index) => {
    const newImage = newImages[index];
    return newImage === undefined || oldImages[index]?.equals(newImage) !== true;
  });
  return pages.length === 0 ? [] : [`look of page ${pages.map((index) => index + 1).join(', ')}`];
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
