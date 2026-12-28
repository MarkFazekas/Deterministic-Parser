import { cpSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import { expect, it } from 'vitest';

import type { Command } from './command.ts';
import { runCompare, runInventory, runMeasure, runScaffold } from './commands.ts';
import { defaultLimits } from './inventory/read-folder.ts';
import { makeFolder } from './testing/make-folder.ts';
import { makePdf, write } from './testing/make-pdf.ts';

const repository = path.join(import.meta.dirname, '../../..');
const sampleFolder = 'libs/generator/templates/invoice/wise-web/0001/samples/required-only';
const coreFolder = 'libs/generator/core/src/lib';
const page = write([10, 80, 'Invoice for the blue garden bench'], [10, 60, 'Alex Sample']);

/** A workspace with one document, and a way to run commands in it. */
function prepare(): {
  workspace: string;
  original: string;
  run: (command: Command, ...args: string[]) => Promise<[isGood: boolean, output: string]>;
} {
  const workspace = makeFolder();
  const original = path.join(workspace, 'documents/one.pdf');
  mkdirSync(path.dirname(original));
  writeFileSync(original, makePdf({ pages: [page] }));
  const run = async (command: Command, ...args: string[]): Promise<[isGood: boolean, output: string]> => {
    const lines: string[] = [];
    const print = (text: string): void => {
      lines.push(text);
    };
    const isGood = await command(args, { workspace, privateFolder: path.join(workspace, 'private'), print });
    return [isGood, lines.join('\n')];
  };
  return { workspace, original, run };
}

/** The folder that a command prints at the end. */
function readFolder(output: string): string {
  return output.replace(/^[^]*: /, '');
}

it('sorts a folder into layouts and recognises an existing template', async () => {
  const { workspace, original, run } = prepare();
  cpSync(path.join(repository, sampleFolder), path.join(workspace, sampleFolder), { recursive: true });
  cpSync(path.join(repository, sampleFolder, 'output.pdf'), path.join(workspace, 'documents/known.pdf'));

  const [isGood, output] = await run(runInventory, path.dirname(original));

  expect(isGood).toBe(true);
  expect(output).toMatch(/^2 layouts: .*layouts\.md$/);
  expect(readFileSync(path.join(workspace, 'private/dev-loop/documents/layouts.md'), 'utf8')).toMatch(
    /\| 1 \| 1 \| 2026-12 \| invoice\/wise-web\/0001 \|/,
  );
});

/** An inventory whose time is over at once. */
const runStopped: Command = async (args, context) =>
  runInventory(args, context, { ...defaultLimits, runMilliseconds: 0 });

it('says how many documents a stopped run left', async () => {
  const { original, run } = prepare();

  expect(await run(runStopped, path.dirname(original))).toStrictEqual([
    false,
    '1 documents are left. Run the same command again.',
  ]);
});

it('measures a PDF and draws its pages', async () => {
  const { original, run } = prepare();

  const [, output] = await run(runMeasure, original);
  const folder = readFolder(output);

  expect(output).toContain('| Alex Sample');
  expect(readFileSync(path.join(folder, 'measurements.txt'), 'utf8')).toContain('| Alex Sample');
  expect(existsSync(path.join(folder, 'page-1.png'))).toBe(true);
});

it('keeps the results of documents with the same name apart', async () => {
  const { workspace, original, run } = prepare();
  const other = path.join(workspace, 'other/one.pdf');
  mkdirSync(path.dirname(other));
  writeFileSync(other, makePdf({ pages: [page.replace('Alex', 'Another')] }));

  const [[, first], [, second], [, again]] = [
    await run(runMeasure, original),
    await run(runMeasure, other),
    await run(runMeasure, path.relative(process.cwd(), original)),
  ];
  const [[, compared], [, comparedOther]] = [
    await run(runCompare, original, original),
    await run(runCompare, original, other),
  ];

  const folder = readFolder(first);

  expect(readFileSync(path.join(folder, 'measurements.txt'), 'utf8')).toContain('| Alex Sample');
  expect(readFolder(second)).not.toBe(readFolder(first));
  expect(readFolder(again)).toBe(readFolder(first));
  expect(readFolder(comparedOther)).not.toBe(readFolder(compared));
});

it('compares two PDFs and draws their differences', async () => {
  const { workspace, original, run } = prepare();
  const ours = path.join(workspace, 'ours.pdf');
  writeFileSync(ours, makePdf({ pages: [page.replace('Alex', 'Another'), page] }));

  expect(await run(runCompare, original, original)).toStrictEqual([true, expect.stringMatching(/^PASS\. /)]);

  const [isGood, output] = await run(runCompare, original, ours);

  expect(isGood).toBe(false);
  expect(output).toMatch(/^page count: 1 became 2\npage 1, text: "Alex Sample".*\nFAIL/);

  const folder = readFolder(output);

  expect(existsSync(path.join(folder, 'difference-1.png'))).toBe(true);
});

it('says how a command is used', async () => {
  const { run } = prepare();

  await expect(run(runCompare, 'one.pdf')).rejects.toThrow('Expected: <original PDF> <our PDF>');
});

it('writes a new template version', async () => {
  const { workspace, run } = prepare();
  for (const file of ['tsconfig.base.json', `${coreFolder}/templates.ts`, `${coreFolder}/registry.spec.ts`]) {
    cpSync(path.join(repository, file), path.join(workspace, file));
  }

  const [, output] = await run(runScaffold, 'invoice/acme/0001');

  expect(output).toContain('invoice/acme/0001/model/project.json');
});
