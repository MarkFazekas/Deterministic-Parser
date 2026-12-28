import { cpSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import { expect, it } from 'vitest';

import { type Command, runCompare, runInventory, runMeasure, runPrivacy, runScaffold } from './commands.ts';
import { runGit } from './run-git.ts';
import { commitAll, initRepository, makeFolder } from './testing/make-folder.ts';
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

it('measures a PDF and draws its pages', async () => {
  const { workspace, original, run } = prepare();
  const folder = path.join(workspace, 'private/dev-loop/measured/one');

  const [, output] = await run(runMeasure, original);

  expect(output).toContain('| Alex Sample');
  expect(readFileSync(path.join(folder, 'measurements.txt'), 'utf8')).toContain('| Alex Sample');
  expect(existsSync(path.join(folder, 'page-1.png'))).toBe(true);
});

it.each([
  { name: 'the same', pages: [page], isGood: true, output: /^page 1, look: 0\.00% differs\nPASS/ },
  { name: 'another look', pages: [`${page} 0 0 50 50 re f`], isGood: false, output: /^page 1, look: \d.*\nFAIL/ },
  { name: 'an extra page', pages: [page, page], isGood: false, output: /^page count: 1 became 2\n/ },
  {
    name: 'another text',
    pages: [page.replace('Alex', 'Another')],
    isGood: false,
    output: /^page 1, text: only in the original: "Alex Sample"/,
  },
])('compares a PDF with $name', async ({ pages, isGood, output }) => {
  const { workspace, original, run } = prepare();
  const ours = path.join(workspace, 'ours.pdf');
  writeFileSync(ours, makePdf({ pages }));

  expect(await run(runCompare, original, ours)).toStrictEqual([isGood, expect.stringMatching(output)]);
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

it('checks the new commits and other files against the originals', async () => {
  const { workspace, original, run } = prepare();
  const text = path.join(workspace, 'body.md');
  mkdirSync(path.join(workspace, 'apps/dev-loop'), { recursive: true });
  writeFileSync(path.join(workspace, 'apps/dev-loop/allowed.txt'), `Alex Sample\nfile ${'0'.repeat(64)} test\n`);
  writeFileSync(path.join(workspace, '.gitignore'), 'private\ndocuments\n');
  initRepository(workspace);
  commitAll(workspace, 'start');
  runGit(workspace, 'update-ref', 'refs/remotes/origin/main', 'HEAD');
  writeFileSync(text, 'For Alex Sample: the blue garden bench');

  await expect(run(runPrivacy)).rejects.toThrow('No originals');

  await run(runInventory, path.dirname(original));

  expect(await run(runPrivacy)).toStrictEqual([
    true,
    'PASS. Compared 0 files and messages with 1 originals, 0 of which have no readable text.',
  ]);
  expect(await run(runPrivacy, text)).toStrictEqual([
    false,
    expect.stringContaining('body.md: phrase: the blue garden bench'),
  ]);
});
