import { globSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import { comparePdfs } from './compare/compare-pdfs.ts';
import { drawDifference } from './compare/draw-difference.ts';
import { describeInventory, describeLayout, takeInventory, type TemplateSample } from './inventory/describe-layouts.ts';
import { type DocumentRecord, readRecord } from './inventory/document-record.ts';
import { readFolder, readRecords } from './inventory/read-folder.ts';
import { describePdf } from './measure/describe-pdf.ts';
import { drawPages, readPdf } from './pdf/open-pdf.ts';
import { type Allowed, checkPrivacy } from './privacy/check-privacy.ts';
import { readPush } from './privacy/pushed-files.ts';
import { scaffoldTemplate } from './scaffold/scaffold-template.ts';

/** Where a command works. */
export interface Context {
  /** Root of the repository. */
  readonly workspace: string;
  /** Holds everything that shows a part of an original; never in git. */
  readonly privateFolder: string;
  readonly print: (text: string) => void;
}

/** Returns whether the command found nothing wrong. */
export type Command = (args: readonly string[], context: Context) => Promise<boolean>;

/** The largest share of a page that may look different. */
const maximumLookDifference = 0.005;
const pictureScale = 2;

/** Sorts the documents of a folder into layouts. Continues where the last run stopped. */
export async function runInventory(args: readonly string[], context: Context): Promise<boolean> {
  const [folder] = takeArguments(args, ['folder with documents']);
  const batch = stateFolder(context, path.basename(path.resolve(folder)));
  const { records, remaining } = await readFolder(folder, path.join(batch, 'documents.jsonl'));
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
  const folder = stateFolder(context, 'measured', path.parse(file).name);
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
  const [original, ours] = files.map((file) => readFileSync(file)) as [Buffer, Buffer];
  const differences = comparePdfs(await readPdf(original), await readPdf(ours));
  for (const { page, kind, message } of differences) {
    context.print(page === undefined ? `${kind}: ${message}` : `page ${String(page)}, ${kind}: ${message}`);
  }
  const folder = stateFolder(context, 'compared', path.parse(files[0]).name);
  const hasSameLook = await compareLooks(original, ours, folder, context);
  const isGood = differences.length === 0 && hasSameLook;
  context.print(`${isGood ? 'PASS' : 'FAIL'}. Pictures: ${folder}`);
  return isGood;
}

/** Draws the pages that both have. Returns whether they look the same. */
async function compareLooks(original: Buffer, ours: Buffer, folder: string, { print }: Context): Promise<boolean> {
  const [pages, ourPages] = [await drawPages(original, 1), await drawPages(ours, 1)];
  const shares = pages.slice(0, ourPages.length).map((page, index) => {
    const { share, png } = drawDifference(page, ourPages[index] ?? page);
    writeFileSync(path.join(folder, `difference-${String(index + 1)}.png`), png);
    print(`page ${String(index + 1)}, look: ${(share * 100).toFixed(2)}% differs`);
    return share;
  });
  return shares.every((share) => share <= maximumLookDifference);
}

/** Writes and registers an empty template version. */
export async function runScaffold(args: readonly string[], { workspace, print }: Context): Promise<boolean> {
  const [template] = takeArguments(args, ['template, such as invoice/wise-web/0001']);
  const files = await scaffoldTemplate(workspace, template);
  print(files.join('\n'));
  return true;
}

/** Fails when the new commits, or a file given besides, contain a part of an original. */
export async function runPrivacy(args: readonly string[], context: Context): Promise<boolean> {
  const originals = readOriginals(context);
  if (originals.length === 0) {
    throw new Error('No originals to compare with. Take the inventory of their folder first.');
  }
  const push = readPush(context.workspace, 'origin/main');
  const files = [...push.files, ...args.map((file) => ({ file, bytes: readFileSync(file) }))];
  const leaks = await checkPrivacy(files, originals, readAllowed(context.workspace, push.publicTexts));
  for (const { file, kind, found } of leaks) {
    context.print(`${file}: ${kind}: ${found}`);
  }
  const unread = originals.filter(({ setAside, texts }) => setAside !== undefined && texts.length === 0);
  context.print(
    `${leaks.length === 0 ? 'PASS' : 'FAIL'}. Compared ${String(files.length)} files and messages with ` +
      `${String(originals.length)} originals, ${String(unread.length)} of which have no readable text.`,
  );
  return leaks.length === 0;
}

function readAllowed(workspace: string, publicTexts: readonly string[]): Allowed {
  const lines = readFileSync(path.join(workspace, 'apps/dev-loop/allowed.txt'), 'utf8').split('\n');
  return {
    texts: [...publicTexts, ...lines],
    files: new Set(lines.flatMap((line) => /^file ([\da-f]{64}) /.exec(line)?.[1] ?? [])),
  };
}

function readOriginals({ privateFolder }: Context): DocumentRecord[] {
  return globSync('dev-loop/*/documents.jsonl', { cwd: privateFolder }).flatMap((file) =>
    readRecords(path.join(privateFolder, file)),
  );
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
