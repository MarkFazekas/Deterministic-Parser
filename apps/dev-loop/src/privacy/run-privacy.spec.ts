import { globSync, mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import { expect, it } from 'vitest';

import type { Command } from '../command.ts';
import { runInventory } from '../commands.ts';
import { runGit } from '../run-git.ts';
import { commitAll, initRepository, makeFolder } from '../testing/make-folder.ts';
import { makePdf, write } from '../testing/make-pdf.ts';
import { runPrivacy } from './run-privacy.ts';

interface Workspace {
  readonly workspace: string;
  readonly originals: string;
  readonly writeText: (file: string, text: string) => string;
  readonly run: (command: Command, ...args: string[]) => Promise<[isGood: boolean, output: string]>;
}

/** A repository whose main branch is public, and a folder with one original beside it. */
function prepare(): Workspace {
  const root = makeFolder();
  const [workspace, originals] = [path.join(root, 'repository'), path.join(root, 'originals')];
  mkdirSync(path.join(workspace, 'apps/dev-loop'), { recursive: true });
  mkdirSync(originals);
  writeFileSync(
    path.join(originals, 'one.pdf'),
    makePdf({ pages: [write([10, 80, 'Repair for Alex Sample'], [10, 60, 'EUR 47.35'], [10, 40, 'EUR 200.00'])] }),
  );
  const writeText = (file: string, text: string): string => {
    writeFileSync(path.join(workspace, file), text);
    return path.join(workspace, file);
  };
  writeText('apps/dev-loop/allowed.txt', 'Invoice Number\n');
  initRepository(workspace);
  commitAll(workspace, 'start');
  runGit(workspace, 'update-ref', 'refs/remotes/origin/main', 'HEAD');
  const run: Workspace['run'] = async (command, ...args) => {
    const lines: string[] = [];
    const print = (text: string): void => {
      lines.push(text);
    };
    const isGood = await command(args, { workspace, privateFolder: path.join(root, 'private'), print });
    return [isGood, lines.join('\n')];
  };
  return { workspace, originals, writeText, run };
}

it('compares with the originals of every inventory', async () => {
  const { originals, writeText, run } = prepare();

  await expect(run(runPrivacy)).rejects.toThrow('No originals');

  await run(runInventory, originals);

  expect(await run(runPrivacy)).toStrictEqual([
    true,
    `PASS. Compared 1 files and messages with 1 originals, 0 of which have no readable text, from:\n  ${originals}`,
  ]);
  expect(await run(runPrivacy, writeText('body.md', 'for alex'))).toStrictEqual([
    false,
    expect.stringMatching(/Reword or invent first; allow only labels[^]*body\.md: name: alex/) as string,
  ]);
});

it('checks the names of branches', async () => {
  const { workspace, originals, run } = prepare();
  await run(runInventory, originals);

  const failure = [false, expect.stringContaining('name of the branch: name: alex') as string];

  expect(await run(runPrivacy, 'refs/heads/fix/alex-sample')).toStrictEqual(failure);

  runGit(workspace, 'switch', '-q', '-c', 'fix/alex-sample');

  expect(await run(runPrivacy)).toStrictEqual(failure);
});

it('fails when an original was added after the inventory', async () => {
  const { originals, run } = prepare();
  await run(runInventory, originals);
  writeFileSync(path.join(originals, 'two.pdf'), 'x');

  expect(await run(runPrivacy)).toStrictEqual([false, expect.stringContaining('two.pdf: new, changed') as string]);
});

it('shows what a push newly allows, and its pictures', async () => {
  const { workspace, originals, writeText, run } = prepare();
  await run(runInventory, originals);
  const template = 'libs/generator/templates/invoice/acme/0001';
  mkdirSync(path.join(workspace, template), { recursive: true });
  writeText(`${template}/a.ts`, '');
  commitAll(workspace, 'add a template');
  runGit(workspace, 'update-ref', 'refs/remotes/origin/main', 'HEAD');
  writeText('apps/dev-loop/allowed.txt', `Invoice Number\nAlex Sample\nfile ${'0'.repeat(64)} test\n`);
  writeText(`${template}/allowed.txt`, 'Repair For Alex\n');
  writeText('input.json', '"data:image/png;base64,AAAA"');
  commitAll(workspace, 'for Alex Sample');

  const [isGood, output] = await run(runPrivacy);

  expect(isGood).toBe(true);
  expect(output).toContain(`Judge each line:\n  Alex Sample\n  file ${'0'.repeat(64)} test\n`);
  expect(output).toContain(
    `Newly allowed in ${template}/allowed.txt, so not reported. Judge each line:\n  Repair For Alex\n`,
  );
  expect(output).not.toContain('  Invoice Number');
  expect(output).toContain('Look at each picture; its text is not checked:\n  input.json\n');
});

it('compares amounts with the layout of the branch, which it remembers', async () => {
  const { workspace, originals, writeText, run } = prepare();
  await run(runInventory, originals);
  const template = 'libs/generator/templates/invoice/acme/0001';
  mkdirSync(path.join(workspace, template), { recursive: true });
  writeText(`${template}/a.ts`, '// EUR 47.35 and EUR 200');
  runGit(workspace, 'switch', '-q', '-c', 'work');
  commitAll(workspace, 'add a file');
  const [layout = ''] = globSync('private/dev-loop/originals/layouts/*.md', { cwd: path.dirname(workspace) });
  const { name } = path.parse(layout);
  const failure = [false, expect.stringMatching(/Judge each:\n {2}200: [^]*a\.ts: amount: 47\.35/) as string];

  expect(await run(runPrivacy)).toStrictEqual([
    false,
    expect.stringMatching(/Run this once with --layout <id>.*:\n {2}libs.*acme\/0001/) as string,
  ]);
  expect(await run(runPrivacy, '--layout', `${name}-a`)).toStrictEqual(failure);
  expect(await run(runPrivacy)).toStrictEqual(failure);
  await expect(run(runPrivacy, '--layout', '00000000')).rejects.toThrow('No originals of a layout 00000000');
  await expect(run(runPrivacy, '--layout', '../x')).rejects.toThrow('No originals of a layout ../x');
});

it('checks a commit without a branch, which cannot remember its layout', async () => {
  const { workspace, originals, run } = prepare();
  await run(runInventory, originals);
  runGit(workspace, 'switch', '-q', '--detach');
  const [layout = ''] = globSync('private/dev-loop/originals/layouts/*.md', { cwd: path.dirname(workspace) });

  const [isGood] = await run(runPrivacy, '--layout', path.parse(layout).name);
  const [isGoodWithout] = await run(runPrivacy);

  expect([isGood, isGoodWithout]).toStrictEqual([true, true]);
});
