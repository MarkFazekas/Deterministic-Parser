import { globSync, mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import { expect, it, vi } from 'vitest';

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

it('tells how many originals have no text to compare, without stopping the push', async () => {
  const { originals, run } = prepare();
  writeFileSync(path.join(originals, 'scan.pdf'), makePdf({ pages: [''] }));
  writeFileSync(path.join(originals, 'stamp.pdf'), makePdf({ pages: [write([10, 80, 'Page 1'])] }));
  await run(runInventory, originals);

  const [isGood, output] = await run(runPrivacy);

  expect(isGood).toBe(true);
  expect(output).toMatch(/^2 originals hold no readable text and were NOT compared; .*dev-loop\/\*\/layouts\.md$/m);
  expect(output).toContain('with 3 originals, 2 of which have no readable text');
});

it('shows what a push newly allows, and its pictures', async () => {
  const { workspace, originals, writeText, run } = prepare();
  await run(runInventory, originals);
  const template = 'libs/generator/templates/invoice/acme/0001';
  mkdirSync(path.join(workspace, template), { recursive: true });
  writeText('apps/dev-loop/allowed.txt', `Invoice Number\nAlex Sample\nfile ${'0'.repeat(64)} test\n`);
  writeText(`${template}/allowed.txt`, 'Repair For Alex\n');
  writeText('input.json', '"data:image/png;base64,AAAA"');
  commitAll(workspace, 'for Alex Sample');

  const [isGood, output] = await run(runPrivacy, '--layout', 'none');

  expect(isGood).toBe(true);
  expect(output).toContain(`Judge each line:\n  Alex Sample\n  file ${'0'.repeat(64)} test\n`);
  expect(output).toContain(
    `Newly allowed in ${template}/allowed.txt, so not reported. Judge each line:\n  Repair For Alex\n`,
  );
  expect(output).not.toContain('  Invoice Number');
  expect(output).toContain('Look at each picture; its text is not checked:\n  input.json\n');
});

const acme = 'libs/generator/templates/invoice/acme/0001';

/** A workspace with an inventory, a public template and the name of the layout of the only original. */
async function prepareLayout(): Promise<Workspace & { layout: string; change: (file: string, text: string) => void }> {
  const prepared = prepare();
  const { workspace, originals, writeText, run } = prepared;
  await run(runInventory, originals);
  const change = (file: string, text: string): void => {
    mkdirSync(path.dirname(path.join(workspace, file)), { recursive: true });
    writeText(file, text);
    commitAll(workspace, 'change');
  };
  change(`${acme}/a.ts`, 'public');
  runGit(workspace, 'update-ref', 'refs/remotes/origin/main', 'HEAD');
  runGit(workspace, 'switch', '-q', '-c', 'work');
  const [file = ''] = globSync('private/dev-loop/originals/layouts/*.md', { cwd: path.dirname(workspace) });
  return { ...prepared, change, layout: path.parse(file).name };
}

it('fails until the layout of a changed template is named, and then remembers it for the next branch', async () => {
  const { workspace, run, change, layout } = await prepareLayout();
  change(`${acme}/a.ts`, '// EUR 47.35 and EUR 200');
  const failure = [false, expect.stringMatching(/Judge each:\n {2}200: [^]*a\.ts: amount: 47\.35/) as string];

  expect(await run(runPrivacy)).toStrictEqual([
    false,
    expect.stringMatching(/No amount was compared for:\n {2}invoice\/acme\/0001/) as string,
  ]);
  expect(await run(runPrivacy, '--layout', `${layout}-a`)).toStrictEqual(failure);

  runGit(workspace, 'switch', '-q', '-c', 'next');

  expect(await run(runPrivacy)).toStrictEqual(failure);
});

it('does not note a layout that does not exist', async () => {
  const { run, change } = await prepareLayout();
  change(`${acme}/a.ts`, 'new');

  await expect(run(runPrivacy, '--layout', '00000000')).rejects.toThrow('No originals of a layout 00000000');
  await expect(run(runPrivacy, '--layout', '../x')).rejects.toThrow('No originals of a layout ../x');
  expect(await run(runPrivacy)).toStrictEqual([false, expect.stringContaining('No amount was compared for') as string]);
});

it('takes a template without originals only when somebody says so', async () => {
  const { run, change } = await prepareLayout();
  change('apps/x/invoice-acme-0001/a.ts', 'EUR 47.35');

  expect(await run(runPrivacy, '--layout', 'none')).toStrictEqual([
    true,
    expect.stringContaining('invoice/acme/0001: nothing, because it was noted that it has no originals') as string,
  ]);
});

it('wants the name of the template when a branch touches several', async () => {
  const { run, change, layout } = await prepareLayout();
  change(`${acme}/a.ts`, 'new');
  change('libs/generator/templates/invoice/other/0001/a.ts', 'EUR 47.35');

  await expect(run(runPrivacy, '--layout', layout)).rejects.toThrow('Name one: --layout invoice/acme/0001=<id>');

  const [, output] = await run(
    runPrivacy,
    '--layout',
    'invoice/acme/0001=none',
    '--layout',
    `invoice/other/0001=${layout}`,
  );

  expect(output).toContain('a.ts: amount: 47.35');
});

/** Commits two samples of the template, so that these texts are fixed. */
function addSamples(change: (file: string, text: string) => void, ...texts: string[]): void {
  const page = write(...texts.map((text, index): [number, number, string] => [10, 80 - index * 15, text]));
  for (const sample of ['one', 'two']) {
    change(`${acme}/samples/${sample}/output.pdf`, makePdf({ pages: [page] }).toString('latin1'));
  }
}

it('shows how many files a layout has, and how many of the fixed texts, without a warning for few', async () => {
  const { run, change, layout } = await prepareLayout();
  change(`${acme}/a.ts`, 'new');

  const [, withoutSamples] = await run(runPrivacy, '--layout', layout);
  addSamples(change, 'Repair for Alex Sample', 'Delivery', 'Warranty', 'Opening hours');
  const [, right] = await run(runPrivacy);

  expect(withoutSamples).toContain(`invoice/acme/0001: ${layout}, 1 files. Too few samples`);
  expect(right).toContain('with 25% of its fixed texts\n');
});

it('warns when a layout that is not noted has more of the fixed texts, and names it', async () => {
  const { workspace, originals, run, change, layout } = await prepareLayout();
  writeFileSync(
    path.join(originals, 'two.pdf'),
    makePdf({
      pages: [write([90, 90, 'Brightwater'], [90, 70, 'Harbour fee'], [10, 80, 'Paid by card at the office'])],
    }),
  );
  await run(runInventory, originals);
  const files = globSync('private/dev-loop/originals/layouts/*.md', { cwd: path.dirname(workspace) });
  const other = files.map((file) => path.parse(file).name).find((name) => name !== layout) ?? '';

  addSamples(change, 'Brightwater', 'Harbour fee', 'Repair for Alex Sample');
  const [, wrong] = await run(runPrivacy, '--layout', layout);
  const [, both] = await run(runPrivacy, '--layout', `${layout},${other}`);
  addSamples(change, 'Brightwater', 'Delivery');
  const [, unclear] = await run(runPrivacy, '--layout', layout);

  expect(wrong).toContain(
    `with 33% of its fixed texts. WARNING: ${other} has 50% of its texts and places and this one 33%, so this is`,
  );
  expect(both).not.toContain('WARNING');
  expect(unclear).toContain(
    `with 0% of its fixed texts. This cannot tell whether it is the right one; ${other} has 50%`,
  );
});

it('remembers the layout of a branch that touches no template', async () => {
  const { workspace, run, change, layout } = await prepareLayout();
  change('notes.md', 'EUR 47.35');

  await run(runPrivacy, '--layout', layout);

  expect(await run(runPrivacy)).toStrictEqual([false, expect.stringContaining('notes.md: amount: 47.35') as string]);

  runGit(workspace, 'switch', '-q', '--detach');
  await run(runPrivacy, '--layout', layout);

  expect(await run(runPrivacy)).toStrictEqual([true, expect.not.stringContaining('this branch') as string]);
});

const cases = 'libs/parser/tests/cases/shipped/invoice';

it.each([
  ['a schema', 'libs/parser/src/deterministic_parser/schemas/invoice/new_web/v0001/schema.py', '# EUR 47.35'],
  ['its case', `${cases}/new-web/0001/plain/expected.json`, '{ "total": "47.35" }'],
  ['its test', 'libs/parser/tests/test_new_web_totals.py', 'TOTAL = "EUR 47.35"'],
  ['its test data', 'libs/parser/tests/made_sales.py', 'TOTAL = "EUR 47.35"'],
])('fails until the layout of %s without a template is named, once for all branches', async (_, file, text) => {
  const { workspace, run, change, layout } = await prepareLayout();
  change('libs/parser/src/deterministic_parser/schemas/invoice/new_web/v0001/check.py', 'public');
  change('libs/parser/tests/new_web.py', 'from made_sales import make_sale');
  runGit(workspace, 'update-ref', 'refs/remotes/origin/main', 'HEAD');
  change(file, text);
  const failure = [false, expect.stringContaining(`${file}: amount: 47.35`) as string];

  const [isGood, output] = await run(runPrivacy);

  expect(isGood).toBe(false);
  expect(output).toMatch(/--layout <name>=<id>[^]*No amount was compared for:\n {2}invoice\/new-web\/0001, a schema/);
  expect(output).toMatch(new RegExp(`NOT compared [^]*  ${file}: no layout is noted for invoice/new-web/0001\n`));
  expect(await run(runPrivacy, '--layout', `invoice/new-web/0001=${layout}`)).toStrictEqual(failure);

  runGit(workspace, 'switch', '-q', '-c', 'next');

  expect(await run(runPrivacy)).toStrictEqual(failure);
});

it('takes a schema without originals when somebody says so, but tells which amounts it did not compare', async () => {
  const { run, change } = await prepareLayout();
  change(`${cases}/other/0001/plain/expected.json`, '{ "total": "47.35" }');

  const [isGood, output] = await run(runPrivacy, '--layout', 'invoice/other/0001=none');

  expect(isGood).toBe(true);
  expect(output).toContain('invoice/other/0001: nothing, because it was noted that it has no originals');
  expect(output).toMatch(/NOT compared .*:\n {2}libs\/parser\/tests\/cases\/shipped\/invoice\/other\/0001\//);
});

it('lists each file that was not compared with a layout of its own, although another one was', async () => {
  const { run, change, layout } = await prepareLayout();
  const [money, other] = ['libs/parser/src/deterministic_parser/money.py', `${cases}/other/0001/plain/expected.json`];
  change(`${acme}/a.ts`, 'EUR 61.80');
  change(`${acme}/samples/61.80.txt`, '');
  change(money, '# such as EUR 61.80');
  change(other, '"61.80"');

  const [isGood, output] = await run(
    runPrivacy,
    '--layout',
    `invoice/acme/0001=${layout}`,
    '--layout',
    'invoice/other/0001=none',
  );
  const [, list = ''] = /NOT compared .*\n((?: {2}.*\n)*)/.exec(output) ?? [];

  expect(isGood).toBe(true);
  expect(
    list
      .trimEnd()
      .split('\n')
      .toSorted((left, right) => left.localeCompare(right)),
  ).toStrictEqual([
    `  ${money}: belongs to no single template or schema`,
    `  ${other}: no layout is noted for invoice/other/0001`,
  ]);
});

it('compares test data without a name with the layout of the template of its schema', async () => {
  const { workspace, run, change, layout } = await prepareLayout();
  change(`${cases}/acme/0001/plain/expected.json`, '{}');
  change('libs/parser/tests/acme.py', 'from made_sales import make_sale');
  runGit(workspace, 'update-ref', 'refs/remotes/origin/main', 'HEAD');
  change('libs/parser/tests/made_sales.py', 'TOTAL = "EUR 47.35"');

  const [, output] = await run(runPrivacy, '--layout', `invoice/acme/0001=${layout}`);

  expect(output).toContain('made_sales.py: amount: 47.35');
  expect(output).not.toContain('NOT compared');
});

it('asks for the layout of a template although its schema was noted before', async () => {
  const { run, change } = await prepareLayout();
  change(`${cases}/other/0001/plain/expected.json`, '{}');

  const [isGood] = await run(runPrivacy, '--layout', 'invoice/other/0001=none');

  expect(isGood).toBe(true);

  change('libs/generator/templates/invoice/other/0001/a.ts', 'new');

  expect(await run(runPrivacy)).toStrictEqual([
    false,
    expect.stringMatching(/No amount was compared for:\n {2}invoice\/other\/0001\n/) as string,
  ]);
});

it.each(['invoice/acme/0001=', '', 'invoice/acme/0001= '])('refuses the empty layout of "%s"', async (given) => {
  const { run, change } = await prepareLayout();
  change(`${acme}/a.ts`, 'new');

  await expect(run(runPrivacy, `--layout=${given}`)).rejects.toThrow('has no id');
  expect(await run(runPrivacy)).toStrictEqual([false, expect.stringContaining('No amount was compared') as string]);
});

it('refuses the layout of a name that the branch does not touch', async () => {
  const { run, change } = await prepareLayout();
  change(`${acme}/a.ts`, 'new');

  await expect(run(runPrivacy, '--layout', 'invoice/acne/0001=none')).rejects.toThrow(
    'does not touch invoice/acne/0001',
  );
});

it('compares a schema with the layouts of all templates of the same name', async () => {
  const { run, change, layout } = await prepareLayout();
  change(`${cases}/acme/0002/plain/expected.json`, '{ "total": "47.35" }');

  const [isGood, output] = await run(runPrivacy, '--layout', `invoice/acme/0001=${layout}`);

  expect(isGood).toBe(false);
  expect(output).toContain(`invoice/acme/0001: ${layout}`);
  expect(output).toContain('expected.json: amount: 47.35');
  expect(output).not.toMatch(/No amount was compared|NOT compared/);
});

it('counts the allowed texts of a template for the schema of the same name only', async () => {
  const { run, change, layout } = await prepareLayout();
  change(`${acme}/allowed.txt`, 'EUR 47.35 for Alex\n');
  change(`${cases}/acme/0001/plain/expected.json`, '"47.35 for Alex"');
  change(`${cases}/other/0001/plain/expected.json`, '"47.35 for Alex"');

  const names = ['invoice/acme/0001', 'invoice/other/0001'];
  const [, output] = await run(runPrivacy, ...names.flatMap((name) => ['--layout', `${name}=${layout}`]));

  expect(output).toContain(`${cases}/other/0001/plain/expected.json: amount: 47.35`);
  expect(output).toContain(`${cases}/other/0001/plain/expected.json: name: alex`);
  expect(output).not.toContain(`${cases}/acme/0001/plain/expected.json: `);
});

it('says which amounts of shared code it did not compare', async () => {
  const { run, change } = await prepareLayout();
  change('libs/parser/src/deterministic_parser/schemas/money.py', '# such as EUR 47.35');
  change('libs/parser/tests/checks.py', 'nothing');

  const [isGood, output] = await run(runPrivacy);

  expect(isGood).toBe(true);
  expect(output).toMatch(/NOT compared .*:\n {2}libs\/parser\/src\/deterministic_parser\/schemas\/money\.py: belongs/);
  expect(output).not.toContain('checks.py');
});

/** Adds letters to the message of the last commit until its short hash has only digits, as 2% of all have. */
function makeHashOfDigits(workspace: string): string {
  const file = path.join(path.dirname(workspace), 'commit');
  let commit = runGit(workspace, 'cat-file', 'commit', 'HEAD').toString('utf8');
  let hash = '';
  while (!/^\d{8}/.test(hash)) {
    commit += 'x';
    writeFileSync(file, commit);
    hash = runGit(workspace, 'hash-object', '-w', '-t', 'commit', file).toString('utf8').trim();
  }
  runGit(workspace, 'reset', '-q', '--hard', hash);
  return hash.slice(0, 8);
}

it('compares the message of a commit, but not its hash, which can look like an amount', async () => {
  const { workspace, run, change } = await prepareLayout();
  change('a.ts', 'nothing');
  makeHashOfDigits(workspace);

  const [, withoutAmount] = await run(runPrivacy);
  runGit(workspace, 'commit', '-q', '--amend', '-m', 'such as EUR 47.35');
  const hash = makeHashOfDigits(workspace);
  const [, withAmount] = await run(runPrivacy);

  expect(withoutAmount).not.toContain('NOT compared');
  expect(withAmount).toMatch(new RegExp(`NOT compared .*:\n {2}message of ${hash}: belongs`));
});

it('does not call a layout right that has none of the texts of the cases of a schema', async () => {
  const { run, change, layout } = await prepareLayout();
  for (const name of ['one', 'two']) {
    const pdf = makePdf({ pages: [write([10, 80, 'Brightwater'])] }).toString('latin1');
    change(`${cases}/other/0001/${name}/document.pdf`, pdf);
  }

  const [, output] = await run(runPrivacy, '--layout', layout);

  expect(output).toContain('with 0% of its fixed texts. This cannot tell whether it is the right one\n');
});

/** Commits a change on the public branch and merges it into the branch `work`. */
function mergePublic(workspace: string, change: () => void, resolve?: () => void): void {
  runGit(workspace, 'switch', '-q', '--detach', 'refs/remotes/origin/main');
  change();
  runGit(workspace, 'update-ref', 'refs/remotes/origin/main', 'HEAD');
  runGit(workspace, 'switch', '-q', 'work');
  if (resolve === undefined) {
    runGit(workspace, 'merge', '-q', '--no-edit', 'refs/remotes/origin/main');
  } else {
    runGit(workspace, 'merge', '-q', '--no-commit', '-s', 'ours', 'refs/remotes/origin/main');
    resolve();
  }
}

const lines = Array.from({ length: 9 }, (_, index) => `line ${String(index)}`);

it('compares nothing that a merge brings from main, also older states of it', async () => {
  const { workspace, run, change, layout } = await prepareLayout();
  const other = 'libs/generator/templates/invoice/other/0001/a.ts';
  mergePublic(workspace, () => {
    change('shared.ts', lines.join('\n'));
  });
  change('shared.ts', ['branch', ...lines].join('\n'));
  await run(runPrivacy, '--layout', layout);
  // The next state of main adds an amount, which the merge joins with the change of the branch.
  mergePublic(workspace, () => {
    change('shared.ts', [...lines, 'EUR 47.35, for Alex'].join('\n'));
    change(other, 'EUR 47.35');
  });
  // Main takes it away again, so only its history has it.
  mergePublic(workspace, () => {
    change('shared.ts', lines.join('\n'));
    change(other, 'nothing');
  });

  const [isGood, output] = await run(runPrivacy);

  expect(output).toContain(`this branch: ${layout}`);
  expect(output).not.toMatch(/47\.35|alex|invoice\/other/i);
  expect(isGood).toBe(true);
});

it('finds a value that somebody typed while resolving a conflict', async () => {
  const { workspace, run, change, layout } = await prepareLayout();
  change('shared.ts', 'ours');
  await run(runPrivacy, '--layout', layout);
  mergePublic(
    workspace,
    () => {
      change('shared.ts', 'theirs');
    },
    () => {
      change('shared.ts', 'ours\ntheirs\nEUR 47.35');
    },
  );
  change('shared.ts', 'clean again');

  expect(await run(runPrivacy)).toStrictEqual([false, expect.stringContaining('shared.ts: amount: 47.35') as string]);
});

it('checks the new name of a file whose content is public, also of an empty one', async () => {
  const { workspace, run, change } = await prepareLayout();
  change('empty.txt', '');
  runGit(workspace, 'update-ref', 'refs/remotes/origin/main', 'HEAD');
  change('samples/alex-sample.txt', '');
  runGit(workspace, 'mv', `${acme}/a.ts`, `${acme}/amount_47.35.ts`);
  commitAll(workspace, 'rename');

  const [isGood, output] = await run(runPrivacy);

  expect(isGood).toBe(false);
  expect(output).toMatch(/name of a file in [\da-f]{8}: name: alex sample/);
  expect(output).toMatch(/No amount was compared for:\n {2}invoice\/acme\/0001/);
});

it('trusts neither a local branch called origin/main nor, with the commit of the remote, its note of it', async () => {
  const { workspace, originals, run, change } = await prepareLayout();
  const publicCommit = runGit(workspace, 'rev-parse', 'refs/remotes/origin/main').toString('utf8').trim();
  change('notes.md', 'for alex');
  runGit(workspace, 'branch', 'origin/main', 'HEAD');

  expect(await run(runPrivacy)).toStrictEqual([false, expect.stringContaining('notes.md: name: alex') as string]);

  runGit(workspace, 'update-ref', 'refs/remotes/origin/main', 'HEAD');
  const privateFolder = path.join(path.dirname(originals), 'private');
  const print = vi.fn<(text: string) => void>();

  expect(await runPrivacy([], { workspace, privateFolder, publicCommit, print })).toBe(false);
  expect(print).toHaveBeenCalledWith(expect.stringContaining('notes.md: name: alex'));
});
