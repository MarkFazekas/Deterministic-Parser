import { createHash } from 'node:crypto';
import { chmodSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import { expect, it } from 'vitest';

import { makeFolder } from '../testing/make-folder.ts';
import { defaultLimits } from './parse-folder.ts';
import { runParse } from './run-parse.ts';
import { type ParserCommand, runParser, shippedParser } from './run-parser.ts';

/** Stands for the parser: a file holds the status that it gives, and the reason or the failure. It notes each call. */
const fakeParser = `
  const { appendFileSync, readFileSync } = require('node:fs');
  const [status, ...words] = readFileSync(process.argv[2], 'utf8').split(' ');
  const detail = words.join(' ');
  appendFileSync(__dirname + '/calls.txt', status + ' ');
  if (status === 'crash') { console.error('no such schema: ' + process.argv[2]); process.exit(1); }
  const isKnown = status === 'complete' || status === 'incomplete';
  console.log(JSON.stringify({
    status,
    schema_version: isKnown ? { document_type: 'invoice', name: 'acme', version: '0001' } : null,
    ...(status === 'unreadable_file' && { reason: detail }),
    ...(status === 'incomplete' && { failure: detail || null }),
    leftovers: status === 'incomplete' ? [{ text: 'Private Person' }] : [],
  }));
  process.exit(isKnown ? 3 : 5);
`;

/** A workspace with a folder of documents, given by name and status, and a way to parse them. */
function prepare(documents: Readonly<Record<string, string>>): {
  workspace: string;
  folder: string;
  batch: string;
  readCalls: () => string[];
  parse: (options?: {
    args?: string[];
    runMilliseconds?: number;
    workers?: number;
  }) => Promise<[isGood: boolean, output: string]>;
} {
  const workspace = path.join(makeFolder(), 'clone');
  const folder = path.join(workspace, 'documents');
  const batch = path.join(workspace, 'private/dev-loop/documents');
  mkdirSync(path.join(workspace, 'libs/parser/src'), { recursive: true });
  mkdirSync(folder);
  for (const [name, status] of Object.entries(documents)) {
    writeFileSync(path.join(folder, name), status);
  }
  const script = path.join(workspace, 'parser.cjs');
  writeFileSync(script, fakeParser);
  writeFileSync(path.join(workspace, 'calls.txt'), '');
  const parser: ParserCommand = [process.execPath, script];
  const parse = async ({ args = [folder], ...limits }: { args?: string[] } = {}): Promise<[boolean, string]> => {
    const lines: string[] = [];
    const print = (text: string): void => {
      lines.push(text);
    };
    const context = { workspace, privateFolder: path.join(workspace, 'private'), print };
    const isGood = await runParse(args, context, { ...defaultLimits, ...limits }, parser);
    return [isGood, lines.join('\n')];
  };
  const readCalls = (): string[] =>
    readFileSync(path.join(workspace, 'calls.txt'), 'utf8')
      .trim()
      .split(' ')
      .toSorted((left, right) => left.localeCompare(right));
  return { workspace, folder, batch, readCalls, parse };
}

/** Writes what the inventory notes about a layout. */
function writeLayout(batch: string, files: readonly string[]): void {
  mkdirSync(path.join(batch, 'layouts'), { recursive: true });
  const lines = files.map((file) => `- 2026-12, 1 p., 595.3 x 841.9, Maker: 2: ${file}`);
  writeFileSync(
    path.join(batch, 'layouts', '1234abcd.md'),
    ['# Layout 1234abcd', ...lines, '- 2/2 Total: 5'].join('\n'),
  );
}

it('prints only counts, and writes the originals that are not complete to the private folder', async () => {
  const { batch, parse } = prepare({
    'a.pdf': 'complete',
    'copy of a.pdf': 'complete',
    'secret: b.pdf': 'incomplete',
    'c.pdf': 'unknown_layout',
  });
  writeLayout(batch, ['copy of a.pdf', 'secret: b.pdf']);

  const [isGood, output] = await parse();

  expect(isGood).toBe(true);
  expect(output).toContain('| complete | invoice/acme/0001 |  | 1 |');
  expect(output).toContain('| unknown_layout |  |  | 1 |');
  expect(output).not.toMatch(/secret|Private/);

  const overview = readFileSync(path.join(batch, 'parsed/clone/statuses.md'), 'utf8').replaceAll(
    /^\| (?!1234abcd)[\da-f]{8}/gm,
    '| id',
  );

  expect(overview.slice(overview.indexOf('| Layout')).split('\n')).toStrictEqual([
    '| Layout | Originals | complete | incomplete | ambiguous | unknown_layout | no_readable_text | unreadable_file |',
    '| --- | --- | --- | --- | --- | --- | --- | --- |',
    '| 1234abcd | 2 | 1 | 1 | 0 | 0 | 0 | 0 |',
    '| none | 1 | 0 | 0 | 0 | 1 | 0 | 0 |',
    '',
    '## Not complete',
    '',
    '| Original | Layout | Status | Schema | Reason | Leftovers | Files |',
    '| --- | --- | --- | --- | --- | --- | --- |',
    '| id | none | unknown_layout |  |  | 0 | c.pdf |',
    '| id | 1234abcd | incomplete | invoice/acme/0001 |  | 1 | secret: b.pdf |',
    '',
  ]);
});

it('parses one layout of the inventory', async () => {
  const { folder, batch, readCalls, parse } = prepare({ 'a.pdf': 'complete', 'b.pdf': 'incomplete' });
  writeLayout(batch, ['b.pdf']);

  const [, output] = await parse({ args: [folder, '1234abcd'] });

  expect(output).toMatch(/statuses-1234abcd\.md$/);
  expect(readCalls()).toStrictEqual(['incomplete']);
  await expect(parse({ args: [folder, 'ffffffff'] })).rejects.toThrow('Nothing to parse in this layout');
});

it('continues a stopped run, and starts again after a change of the parser', async () => {
  const { workspace, readCalls, parse } = prepare({ 'a.pdf': 'complete', 'b.pdf': 'incomplete' });

  expect(await parse({ runMilliseconds: 0 })).toStrictEqual([
    false,
    '2 originals are left. Run the same command again.',
  ]);

  await parse();
  await parse();

  expect(readCalls()).toStrictEqual(['complete', 'incomplete']);

  writeFileSync(path.join(workspace, 'libs/parser/src/schema.py'), 'changed');
  await parse();
  writeFileSync(path.join(workspace, 'uv.lock'), 'changed');
  await parse();

  expect(readCalls()).toStrictEqual(['complete', 'complete', 'complete', 'incomplete', 'incomplete', 'incomplete']);
});

it('counts by reason, and names only the class of an error, because its message can hold a text', async () => {
  const { batch, parse } = prepare({
    'a.pdf': 'unreadable_file encrypted',
    'b.pdf': 'incomplete KeyError: Private Person',
    'c.pdf': 'incomplete The data does not fit the output model: Private Person',
  });

  const [, output] = await parse();

  expect(output).toContain('| unreadable_file |  | encrypted | 1 |');
  expect(output).toContain('| incomplete | invoice/acme/0001 | KeyError | 1 |');
  expect(output).toContain('| incomplete | invoice/acme/0001 | does not fit the output model | 1 |');

  const overview = readFileSync(path.join(batch, 'parsed/clone/statuses.md'), 'utf8');

  expect(overview).toContain('| incomplete | invoice/acme/0001 | KeyError | 1 | b.pdf |');
  expect(overview + output).not.toContain('Private');
});

it('tries again after a finished run what may have failed only by chance', async () => {
  const { readCalls, parse } = prepare({
    'a.pdf': 'unreadable_file damaged',
    'b.pdf': 'unreadable_file timeout',
    'c.pdf': 'unreadable_file crashed',
    'd.pdf': 'unreadable_file too_much_memory',
  });

  await parse();
  await parse();

  expect(readCalls()).toHaveLength(7);
});

it('stops at the first failure of the parser itself, and names the original only by its id', async () => {
  const { folder, readCalls, parse } = prepare({ 'a.pdf': 'crash', 'b.pdf': 'complete' });

  const id = createHash('sha256').update('crash').digest('hex').slice(0, 8);

  await expect(parse({ workers: 1 })).rejects.toThrow(
    // The whole message, so that it has no path and nothing that the parser wrote.
    new Error(`The parser gave no result for the original ${id}, exit code 1. Run its command line to see why.`),
  );
  expect(readCalls()).toStrictEqual(['crash']);
  await expect(runParser(['no-such-program'], path.join(folder, 'a.pdf'))).rejects.toThrow('ENOENT');
});

it('goes on after a file that cannot be opened', async () => {
  const { folder, readCalls, parse } = prepare({ 'a.pdf': 'complete', 'b.pdf': 'complete too' });
  chmodSync(path.join(folder, 'a.pdf'), 0);

  const [isGood, output] = await parse();

  expect(isGood).toBe(true);
  expect(output).toContain('| unreadable_file |  | cannot_be_opened | 1 |');
  expect(output).toContain('| complete | invoice/acme/0001 |  | 1 |');
  expect(readCalls()).toStrictEqual(['complete']);
});

it('refuses a wrong call and an empty folder', async () => {
  const { folder, batch, parse } = prepare({});

  await expect(parse({ args: [] })).rejects.toThrow('Expected: <folder with documents> [layout]');
  await expect(parse({ args: [folder, 'a', 'b'] })).rejects.toThrow('Expected:');
  await expect(parse()).rejects.toThrow('Nothing to parse in the folder');

  mkdirSync(batch, { recursive: true });
  writeFileSync(path.join(batch, 'folder.json'), JSON.stringify({ folder: '/another/documents', files: [] }));

  await expect(parse()).rejects.toThrow('Another folder with this name');
});

it('calls the command line of the parser in its own workspace', () => {
  expect(shippedParser('/clone').join(' ')).toBe('uv run --project /clone deterministic-parser parse');
});
