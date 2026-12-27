import type { TemplateId } from '@generator/shared';
import { describe, expect, it } from 'vitest';

import { type ExitCode, runCli } from './cli';

interface Outcome {
  exitCode: ExitCode;
  output: string;
  error: string;
}

interface Surroundings {
  templates?: readonly TemplateId[];
  readFile?: (file: string) => string;
}

function run(args: readonly string[], { templates = [], readFile = String }: Surroundings = {}): Outcome {
  let output = '';
  let error = '';
  const exitCode = runCli(args, {
    templates,
    readFile,
    writeOutput: (text) => (output += text),
    writeError: (text) => (error += text),
  });
  return { exitCode, output, error };
}

function fill(text: string): Outcome {
  return run(['fill', 'invoice.json'], { readFile: (file) => (file === 'invoice.json' ? text : '') });
}

function failToRead(): never {
  throw new Error('no such file');
}

describe('list', () => {
  it('prints document type, name and version, one template per line', () => {
    const templates = [
      { documentType: 'invoice', name: 'example', version: '0001' },
      { documentType: 'invoice', name: 'example', version: '0002' },
    ];

    expect(run(['list'], { templates })).toStrictEqual({
      exitCode: 0,
      output: 'invoice/example/0001\ninvoice/example/0002\n',
      error: '',
    });
  });
});

describe('fill', () => {
  const invoice = { template: 'invoice/wise-web/0001', currency: 'USD' };

  it('prints the filled document', () => {
    const { exitCode, output, error } = fill(JSON.stringify({ ...invoice, invoiceNumber: 'INV-1' }));

    expect(exitCode).toBe(0);
    expect(output).toMatch(/^<!DOCTYPE html>[^]*INV-1[^]*<\/html>\n$/);
    expect(error).toBe('');
  });

  it('prints one problem per line with the path of its field', () => {
    const item = { unitCost: '1', quantity: '1', price: '1' };

    expect(fill(JSON.stringify({ ...invoice, items: [item], '\u{1B}[2J': '' }))).toStrictEqual({
      exitCode: 3,
      output: '',
      error: 'items[0].price: Unknown field\n"\\u001b[2J": Unknown field\n',
    });
  });

  it('names the document when the problem is not in a field', () => {
    expect(fill('[]').error).toMatch(/^document: /);
  });

  it('rejects a file that is not JSON', () => {
    const { exitCode, output, error } = fill('{');

    expect(exitCode).toBe(3);
    expect(output).toBe('');
    expect(error).toMatch(/^Not a JSON file: SyntaxError: /);
  });

  it('says why a file cannot be read', () => {
    expect(run(['fill', 'missing.json'], { readFile: failToRead })).toStrictEqual({
      exitCode: 2,
      output: '',
      error: 'Cannot read the file: Error: no such file\n',
    });
  });
});

describe('help', () => {
  it.each(['help', '--help'])('%s prints the commands to the standard output', (command) => {
    const { exitCode, output, error } = run([command]);

    expect(exitCode).toBe(0);
    expect(output).toContain('List the available templates');
    expect(error).toBe('');
  });
});

describe('usage errors', () => {
  it.each([
    { args: [], message: 'Missing command.' },
    { args: ['lst'], message: 'Unknown command: lst' },
    { args: ['list', 'invoice', '--all'], message: 'Unexpected argument: invoice --all' },
    { args: ['help', 'list'], message: 'Unexpected argument: list' },
    { args: ['fill'], message: 'Missing file.' },
    { args: ['fill', 'one.json', 'two.json'], message: 'Unexpected argument: two.json' },
  ])('$message', ({ args, message }) => {
    const { exitCode, output, error } = run(args);

    expect(exitCode).toBe(2);
    expect(output).toBe('');
    expect(error).toContain(`${message}\n\nUsage:`);
  });
});
