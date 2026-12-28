import { globSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import type { Context } from './command.ts';
import { compareDocuments } from './compare/compare-documents.ts';
import { describeInventory, describeLayout, takeInventory, type TemplateSample } from './inventory/describe-layouts.ts';
import { readRecord } from './inventory/document-record.ts';
import { noteFolder } from './inventory/originals.ts';
import { defaultLimits, readFolder } from './inventory/read-folder.ts';
import { describePdf } from './measure/describe-pdf.ts';
import { hashBytes } from './pdf/fingerprint.ts';
import { drawPages, readPdf } from './pdf/open-pdf.ts';
import { scaffoldTemplate } from './scaffold/scaffold-template.ts';

const pictureScale = 2;

/** Sorts the documents of a folder into layouts. Continues where the last run stopped. */
export async function runInventory(
  args: readonly string[],
  context: Context,
  limits = defaultLimits,
): Promise<boolean> {
  const [folder] = takeArguments(args, ['folder with documents']);
  const batch = stateFolder(context, path.basename(path.resolve(folder)));
  noteFolder(batch, folder);
  const { records, remaining } = await readFolder(folder, path.join(batch, 'documents.jsonl'), limits);
  if (remaining > 0) {
    context.print(`${String(remaining)} documents are left. Run the same command again.`);
    return false;
  }
  const inventory = takeInventory(records, await readSamples(context.workspace));
  // Layouts of an earlier run may have other names.
  rmSync(path.join(batch, 'layouts'), { recursive: true, force: true });
  mkdirSync(path.join(batch, 'layouts'));
  for (const layout of inventory.layouts) {
    writeFileSync(path.join(batch, 'layouts', `${layout.id}.md`), describeLayout(layout));
  }
  const overview = path.join(batch, 'layouts.md');
  writeFileSync(overview, describeInventory(inventory));
  context.print(`${String(inventory.layouts.length)} layouts: ${overview}`);
  return true;
}

/** Prints the measurements of a PDF and draws its pages. */
export async function runMeasure(args: readonly string[], context: Context): Promise<boolean> {
  const [file] = takeArguments(args, ['PDF file']);
  const bytes = readFileSync(file);
  const folder = resultFolder(context, 'measured', file);
  const description = describePdf(await readPdf(bytes));
  writeFileSync(path.join(folder, 'measurements.txt'), description);
  const pages = await drawPages(bytes, pictureScale);
  for (const [index, { png }] of pages.entries()) {
    writeFileSync(path.join(folder, `page-${String(index + 1)}.png`), png);
  }
  context.print(`${description}\nPictures of the pages: ${folder}`);
  return true;
}

/** Compares our PDF with the original against the written limits. */
export async function runCompare(args: readonly string[], context: Context): Promise<boolean> {
  const files = takeArguments(args, ['original PDF', 'our PDF']);
  const folder = resultFolder(context, 'compared', ...files);
  const { differences, pictures } = await compareDocuments(readFileSync(files[0]), readFileSync(files[1]));
  for (const { page, kind, message } of differences) {
    context.print(page === undefined ? `${kind}: ${message}` : `page ${String(page)}, ${kind}: ${message}`);
  }
  for (const [index, png] of pictures.entries()) {
    writeFileSync(path.join(folder, `difference-${String(index + 1)}.png`), png);
  }
  context.print(`${differences.length === 0 ? 'PASS' : 'FAIL'}. Pictures: ${folder}`);
  return differences.length === 0;
}

/** Writes and registers an empty template version. */
export async function runScaffold(args: readonly string[], { workspace, print }: Context): Promise<boolean> {
  const [template] = takeArguments(args, ['template, such as invoice/wise-web/0001']);
  const files = await scaffoldTemplate(workspace, template);
  print(files.join('\n'));
  return true;
}

async function readSamples(workspace: string): Promise<TemplateSample[]> {
  const folder = path.join(workspace, 'libs/generator/templates');
  return Promise.all(
    globSync('*/*/*/samples/*/output.pdf', { cwd: folder }).map(async (file) => ({
      template: file.split(path.sep).slice(0, 3).join('/'),
      record: await readRecord(file, readFileSync(path.join(folder, file))),
    })),
  );
}

function stateFolder({ privateFolder }: Context, ...names: string[]): string {
  const folder = path.join(privateFolder, 'dev-loop', ...names);
  mkdirSync(folder, { recursive: true });
  return folder;
}

/** A folder that no other files share: the name of the first file, and a hash of where all of them are. */
function resultFolder(context: Context, kind: string, ...files: readonly [string, ...string[]]): string {
  const places = files.map((file) => path.resolve(file)).join('\n');
  return stateFolder(context, kind, `${path.parse(files[0]).name}-${hashBytes(Buffer.from(places)).slice(0, 8)}`);
}

/** Returns exactly the named arguments. */
function takeArguments<const Names extends readonly string[]>(
  args: readonly string[],
  names: Names,
): { [Index in keyof Names]: string } {
  if (args.length !== names.length) {
    throw new Error(`Expected: <${names.join('> <')}>`);
  }
  return args as { [Index in keyof Names]: string };
}
