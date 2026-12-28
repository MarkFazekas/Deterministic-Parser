import { mkdirSync, writeFileSync } from 'node:fs';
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
  writeFileSync(path.join(originals, 'one.pdf'), makePdf({ pages: [write([10, 80, 'Repair for Alex Sample'])] }));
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
  writeText('apps/dev-loop/allowed.txt', `Invoice Number\nAlex Sample\nfile ${'0'.repeat(64)} test\n`);
  writeText('input.json', '"data:image/png;base64,AAAA"');
  commitAll(workspace, 'for Alex Sample');

  const [isGood, output] = await run(runPrivacy);

  expect(isGood).toBe(true);
  expect(output).toContain(`Judge each line:\n  Alex Sample\n  file ${'0'.repeat(64)} test\n`);
  expect(output).not.toContain('  Invoice Number');
  expect(output).toContain('Look at each picture; its text is not checked:\n  input.json\n');
});
