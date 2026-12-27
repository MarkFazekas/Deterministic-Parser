import { styleText } from 'node:util';

import { describe, expect, it, vi } from 'vitest';

import { type CliContext, runCli } from './cli';
import type { ExitCode } from './cli-error';

interface Outcome {
  exitCode: ExitCode;
  output: string;
  error: string;
}

const doNothing: Omit<CliContext, 'writeOutput' | 'writeError'> = {
  templates: [],
  readFile: String,
  writeFile: () => undefined,
  renderPdf: () => Promise.resolve(new Uint8Array()),
};

async function run(args: readonly string[], context: Partial<CliContext> = {}): Promise<Outcome> {
  let output = '';
  let error = '';
  const exitCode = await runCli(args, {
    ...doNothing,
    ...context,
    writeOutput: (text) => (output += text),
    writeError: (text) => (error += text),
  });
  return { exitCode, output, error };
}

function fill(text: string): Promise<Outcome> {
  return run(['fill', 'invoice.json'], { readFile: (file) => (file === 'invoice.json' ? text : '') });
}

function failToAccess(): never {
  throw new Error('no such file');
}

const invoice = { template: 'invoice/wise-web/0001', currency: 'USD' };

describe('list', () => {
  it('prints document type, name and version, one template per line', async () => {
    const templates = [
      { documentType: 'invoice', name: 'example', version: '0001' },
      { documentType: 'invoice', name: 'example', version: '0002' },
    ];

    expect(await run(['list'], { templates })).toStrictEqual({
      exitCode: 0,
      output: 'invoice/example/0001\ninvoice/example/0002\n',
      error: '',
    });
  });
});

describe('fill', () => {
  it('prints the filled document', async () => {
    const { exitCode, output, error } = await fill(JSON.stringify({ ...invoice, invoiceNumber: 'INV-1' }));

    expect(exitCode).toBe(0);
    expect(output).toMatch(/^<!DOCTYPE html>[^]*INV-1[^]*<\/html>\n$/);
    expect(error).toBe('');
  });

  it('prints one problem per line with the path of its field', async () => {
    const item = { unitCost: '1', quantity: '1', price: '1' };

    expect(await fill(JSON.stringify({ ...invoice, items: [item], '\u{1B}[2J': '' }))).toStrictEqual({
      exitCode: 3,
      output: '',
      error: 'items[0].price: Unknown field\n"\\u001b[2J": Unknown field\n',
    });
  });

  it('names the document when the problem is not in a field', async () => {
    const { error } = await fill('[]');

    expect(error).toMatch(/^document: /);
  });

  it('rejects a file that is not JSON', async () => {
    const { exitCode, output, error } = await fill('{');

    expect(exitCode).toBe(3);
    expect(output).toBe('');
    expect(error).toMatch(/^Not a JSON file: SyntaxError: /);
  });

  it('says why a file cannot be read', async () => {
    expect(await run(['fill', 'missing.json'], { readFile: failToAccess })).toStrictEqual({
      exitCode: 2,
      output: '',
      error: 'Cannot read the file: Error: no such file\n',
    });
  });
});

function readInvoice(): string {
  return JSON.stringify({ ...invoice, invoiceNumber: 'INV-1' });
}

function failToRender(): Promise<never> {
  // Red, as Playwright prints it.
  return Promise.reject(new Error(styleText('red', 'no browser', { validateStream: false })));
}

describe('render', () => {
  const pdf = new Uint8Array([1, 2, 3]);

  it('writes the PDF of the filled document, which uses the bundled fonts only', async () => {
    const renderPdf = vi.fn<CliContext['renderPdf']>().mockResolvedValue(pdf);
    const writeFile = vi.fn<CliContext['writeFile']>();
    const outcome = await run(['render', 'invoice.json', 'invoice.PDF'], {
      readFile: readInvoice,
      renderPdf,
      writeFile,
    });

    expect(outcome).toStrictEqual({ exitCode: 0, output: '', error: '' });
    expect(writeFile.mock.calls).toStrictEqual([['invoice.PDF', pdf]]);
    expect(renderPdf.mock.calls).toStrictEqual([[expect.stringMatching(/family: "Arial"[^]*INV-1/)]]);
  });

  it('writes no file for invalid input', async () => {
    const writeFile = vi.fn<CliContext['writeFile']>();
    const outcome = await run(['render', 'invoice.json', 'invoice.pdf'], { readFile: () => '{}', writeFile });

    expect(outcome.exitCode).toBe(3);
    expect(outcome.error).toMatch(/^template: /);
    expect(writeFile).not.toHaveBeenCalled();
  });

  it('has its own exit code for a rendering failure', async () => {
    const writeFile = vi.fn<CliContext['writeFile']>();

    expect(
      await run(['render', 'invoice.json', 'invoice.pdf'], {
        readFile: readInvoice,
        renderPdf: failToRender,
        writeFile,
      }),
    ).toStrictEqual({
      exitCode: 4,
      output: '',
      error: 'Cannot make the PDF: Error: no browser\n',
    });
    expect(writeFile).not.toHaveBeenCalled();
  });

  it('says why the PDF cannot be written', async () => {
    expect(
      await run(['render', 'invoice.json', 'invoice.pdf'], { readFile: readInvoice, writeFile: failToAccess }),
    ).toStrictEqual({
      exitCode: 2,
      output: '',
      error: 'Cannot write the file: Error: no such file\n',
    });
  });
});

describe('a large input', () => {
  it('has room for a logo of 5 MB in Base64', async () => {
    const terms = 'x'.repeat((5 * 1024 * 1024 * 4) / 3);
    const { exitCode } = await fill(JSON.stringify({ ...invoice, terms }));

    expect(exitCode).toBe(0);
  });

  it('is rejected above the limit', async () => {
    expect(await fill('x'.repeat(10_000_001))).toStrictEqual({
      exitCode: 3,
      output: '',
      error: 'The file is longer than 10000000 characters\n',
    });
  });
});

describe('unexpected errors', () => {
  it('are not hidden', async () => {
    const templates = { [Symbol.iterator]: failToAccess } as unknown as CliContext['templates'];

    await expect(run(['list'], { templates })).rejects.toThrow('no such file');
  });
});

describe('help', () => {
  it.each(['help', '--help'])('%s prints the commands to the standard output', async (command) => {
    const { exitCode, output, error } = await run([command]);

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
    { args: ['render'], message: 'Missing file.' },
    { args: ['render', 'one.json'], message: 'Missing PDF file.' },
    { args: ['render', 'one.json', 'two.json'], message: 'The name of the PDF file must end with .pdf: two.json' },
    { args: ['fill', 'one.json', 'two.json'], message: 'Unexpected argument: two.json' },
  ])('$message', async ({ args, message }) => {
    const { exitCode, output, error } = await run(args);

    expect(exitCode).toBe(2);
    expect(output).toBe('');
    expect(error).toContain(`${message}\n\nUsage:`);
  });
});
