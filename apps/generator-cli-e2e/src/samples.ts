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

/** Keeps the samples of a template or a version of it, such as `invoice/wise-web`, and all of them without a name. */
export function chooseSamples<Sample extends SamplePair>(samples: readonly Sample[], template = ''): Sample[] {
  const chosen = samples.filter(({ name }) => template === '' || name.startsWith(`${template}/`));
  if (chosen.length === 0) {
    throw new Error(`No template with samples has the name ${template}`);
  }
  return chosen;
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

/** What a user changes in the print dialog of the browser. */
export interface PrintSettings {
  /** 1 is the original size. */
  readonly scale?: number;
  /** All four margins in millimetres, instead of those of the document. */
  readonly margin?: number;
  readonly hasHeaderAndFooter?: boolean;
}

/** A sample pair with a second PDF, printed as the browser prints the document of the UI. */
export interface BrowserSample extends SamplePair {
  readonly browserPdf: string;
  readonly settings: PrintSettings;
}

/** The PDFs printed by a browser: the sample, the end of the file name, and the settings of the print dialog. */
const browserPrints: readonly (readonly [sample: string, suffix: string, settings: PrintSettings])[] = [
  ['standard', '', {}],
  ['standard', '-scale-80', { scale: 0.8 }],
  ['standard', '-margins', { margin: 10 }],
  // With the narrow margins of the document, Chromium leaves its header and footer out.
  ['standard', '-header-footer', { margin: 10, hasHeaderAndFooter: true }],
  ['several-pages', '-scale-80', { scale: 0.8 }],
  ['several-pages', '-header-footer', { margin: 10, hasHeaderAndFooter: true }],
];

/** Finds the samples of Wise Web that also have PDFs printed by a browser. */
export function findBrowserSamples(): BrowserSample[] {
  const samples = findSamples();
  return browserPrints.flatMap(([sampleName, suffix, settings]) =>
    samples
      .filter(({ name }) => name === `invoice/wise-web/0001/samples/${sampleName}`)
      .map((sample) => ({
        ...sample,
        browserPdf: path.join(path.dirname(sample.pdf), `output-browser${suffix}.pdf`),
        settings,
      })),
  );
}
