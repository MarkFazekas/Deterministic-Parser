import { globSync } from 'node:fs';
import path from 'node:path';

const templatesFolder = path.join(import.meta.dirname, '../../../libs/generator/templates');

/** An input file and the PDF that the CLI made from it. */
export interface SamplePair {
  /** Template and name of the sample, such as `invoice/wise-web/0001/samples/standard`. */
  readonly name: string;
  readonly input: string;
  readonly pdf: string;
}

/** Finds the sample pairs of every template. The PDF of a new pair does not exist yet. */
export function findSamples(): SamplePair[] {
  return globSync('**/samples/*/input.json', { cwd: templatesFolder }).map((file) => {
    const folder = path.dirname(file);
    return {
      name: folder.replaceAll('\\', '/'),
      input: path.join(templatesFolder, file),
      pdf: path.join(templatesFolder, folder, 'output.pdf'),
    };
  });
}

/** The samples that also have a PDF with the installed original font: what a reader meets on one and on several pages. */
const originalFontSamples = new Set([
  'invoice/wise-classic/0001/samples/standard',
  'invoice/wise-web/0001/samples/standard',
  'invoice/wise-web/0001/samples/several-pages',
]);

/** A sample pair with a second PDF, in which Arial takes the place of Arimo. */
export interface OriginalFontSample extends SamplePair {
  readonly originalPdf: string;
}

/** Finds the samples with a second PDF, which only a machine with the original font can make. */
export function findOriginalFontSamples(): OriginalFontSample[] {
  return findSamples()
    .filter(({ name }) => originalFontSamples.has(name))
    .map((sample) => ({ ...sample, originalPdf: path.join(path.dirname(sample.pdf), 'output-arial.pdf') }));
}
