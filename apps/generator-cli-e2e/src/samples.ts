import { globSync } from 'node:fs';
import path from 'node:path';

export const templatesFolder = path.join(import.meta.dirname, '../../../libs/generator/templates');

/** An input file and the PDF that the CLI made from it. */
export interface SamplePair {
  /** Template and name of the sample, such as `invoice/wise-web/0001/samples/standard`. */
  readonly name: string;
  readonly input: string;
  readonly pdf: string;
}

/** Path of the stored image of one page, relative to the templates. */
export function pageImage({ name }: SamplePair, pageIndex: number): string[] {
  return [...name.split('/'), `page-${String(pageIndex + 1)}.png`];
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
