import { styleText } from 'node:util';

import { listTemplates } from '@generator/core';
import { formatTemplateId } from '@generator/shared';
import { Ajv2020 } from 'ajv/dist/2020.js';
import { describe, expect, it, vi } from 'vitest';

import { runCli } from './cli';
import type { ExitCode } from './cli-error';
import type { CliContext } from './context';

interface Outcome {
  exitCode: ExitCode;
  output: string;
  error: string;
}

function encode(text: string): Uint8Array {
  return new TextEncoder().encode(text);
}

const doNothing: Omit<CliContext, 'writeOutput' | 'writeError'> = {
  templates: [],
  readFile: encode,
  writeFile: () => undefined,
  renderPdf: () => Promise.resolve(new Uint8Array()),
  untilStopped: () => Promise.resolve(),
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
  return run(['fill', 'invoice.json'], { readFile: (file) => encode(file === 'invoice.json' ? text : '') });
}

function failToAccess(): never {
  throw new Error('no such file');
}

const validTemplates =
  'Valid templates: invoice/wise-classic/0001, invoice/wise-web/0001, transaction-statement/card-payment/0001';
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
    expect(error).toMatch(/^document: Not a JSON file: SyntaxError: /);
  });

  it('rejects a file that is not in UTF-8 as a problem of the document', async () => {
    // In Latin-1, a lone byte stands for the letter.
    const readFile = (): Uint8Array => Uint8Array.of(0x22, 0xe9, 0x22);

    expect(await run(['fill', 'invoice.json'], { readFile })).toStrictEqual({
      exitCode: 3,
      output: '',
      error: 'document: The file is not in UTF-8. Save it again with this encoding\n',
    });
  });

  it.each([
    { text: '{ "cardNumber": 4000000000000002x }', place: 'position 32 (line 1 column 33)' },
    { text: '{\n  "cardNumber": tree, "iban": "4000000000000002"\n}', place: 'position 20 (line 2 column 19)' },
    { text: 'x4000000000000002', place: 'position 0 (line 1 column 1)' },
  ])('says where $text is not JSON without repeating it', async ({ text, place }) => {
    const { error } = await fill(text);

    expect(error).toContain(place);
    expect(error).not.toMatch(/0000|iban/);
  });

  it('has its own exit code for an unknown template and lists the valid ones', async () => {
    expect(await fill('{ "template": "invoice/other/0001" }')).toStrictEqual({
      exitCode: 5,
      output: '',
      error: `template: Unknown template "invoice/other/0001". ${validTemplates}\n`,
    });
  });

  it('says why a file cannot be read', async () => {
    expect(await run(['fill', 'missing.json'], { readFile: failToAccess })).toStrictEqual({
      exitCode: 2,
      output: '',
      error: 'Cannot read the file: Error: no such file\n',
    });
  });
});

function validate(text: string, ...options: string[]): Promise<Outcome> {
  return run(['validate', 'invoice.json', ...options], { readFile: () => encode(text) });
}

describe('validate', () => {
  it('is silent about a valid file', async () => {
    expect(await validate(JSON.stringify(invoice))).toStrictEqual({ exitCode: 0, output: '', error: '' });
  });

  it('prints an empty list of problems as JSON for a valid file', async () => {
    expect(await validate(JSON.stringify(invoice), '--json')).toStrictEqual({
      exitCode: 0,
      output: '{"problems":[]}\n',
      error: '',
    });
  });

  it('prints every problem as text', async () => {
    const items = [{ unitCost: '1' }, { quantity: '1', price: '1' }];

    expect(await validate(JSON.stringify({ ...invoice, currency: 'usd', items, 'a.b': '' }))).toStrictEqual({
      exitCode: 3,
      output: '',
      error:
        'currency: Must be the code of a supported currency, such as "USD"\n' +
        'items[1].price: Unknown field\n' +
        '"a.b": Unknown field\n',
    });
  });

  it('prints every problem as JSON', async () => {
    const items = [{ unitCost: '1' }, { quantity: '1', price: '1' }];
    const text = JSON.stringify({ ...invoice, currency: 'usd', items, 'a.b': '' });
    const { exitCode, output, error } = await run(['validate', '--json', 'invoice.json'], {
      readFile: () => encode(text),
    });

    expect({ exitCode, error }).toStrictEqual({ exitCode: 3, error: '' });
    expect(JSON.parse(output)).toStrictEqual({
      problems: [
        { path: ['currency'], message: 'Must be the code of a supported currency, such as "USD"' },
        { path: ['items', 1, 'price'], message: 'Unknown field' },
        { path: ['a.b'], message: 'Unknown field' },
      ],
    });
  });

  it.each([
    { name: 'a file that is not JSON', text: '{ "a\n', exitCode: 3 },
    { name: 'a file that is too long', text: 'x'.repeat(10_000_001), exitCode: 3 },
    { name: 'a document that is a list', text: '[]', exitCode: 3 },
    { name: 'a missing template name', text: '{}', exitCode: 3 },
    { name: 'an unknown template', text: '{ "template": "other" }', exitCode: 5 },
    { name: 'a problem in a list', text: JSON.stringify({ ...invoice, items: [{ quantity: 1 }] }), exitCode: 3 },
  ])('says the same as text and as JSON about $name', async ({ text, exitCode }) => {
    const asText = await validate(text);
    const asJson = await validate(text, '--json');
    const { problems } = JSON.parse(asJson.output) as { problems: { path: (string | number)[]; message: string }[] };
    const [{ path, message } = { path: [], message: '' }] = problems;
    const field = path.join('.').replaceAll(/\.(\d+)/g, '[$1]') || 'document';

    expect([asText.exitCode, asJson.exitCode]).toStrictEqual([exitCode, exitCode]);
    expect(problems).toHaveLength(1);
    const line = message.replaceAll('\n', String.raw`\u000a`);
    expect(asText.error).toBe(`${field}: ${line}\n`);
  });

  it.each([[], ['--json']])('sends no control character of the file to the terminal %j', async (...options) => {
    const clearScreen = `${String.fromCodePoint(0x1b)}[2J`;
    // The same command, starting with a single control character.
    const shortClearScreen = `${String.fromCodePoint(0x9b)}2J`;
    const text = JSON.stringify({ template: `${clearScreen}${shortClearScreen}\n` });
    const { output, error } = await validate(text, ...options);

    expect(output + error).toContain(String.raw`\u009b2J`);
    expect((output + error).trimEnd()).not.toMatch(/\p{Cc}/u);
  });

  it('reports a file that cannot be read as text only', async () => {
    expect(await run(['validate', 'missing.json', '--json'], { readFile: failToAccess })).toStrictEqual({
      exitCode: 2,
      output: '',
      error: 'Cannot read the file: Error: no such file\n',
    });
  });
});

interface JsonSchema {
  readonly description?: string;
  readonly properties?: Readonly<Record<string, JsonSchema>>;
  readonly items?: JsonSchema;
}

async function readSchema(template: string): Promise<JsonSchema> {
  const { output } = await run(['schema', template]);
  return JSON.parse(output) as JsonSchema;
}

/** Every field with its description. */
function findFields({ properties = {}, items }: JsonSchema): [name: string, description: string | undefined][] {
  const fields = Object.entries(properties).flatMap(([name, field]) => [
    [name, field.description] as [string, string | undefined],
    ...findFields(field),
  ]);
  return items === undefined ? fields : [...fields, ...findFields(items)];
}

describe('schema', () => {
  it.each(listTemplates().map((template) => formatTemplateId(template)))(
    'describes %s and every field of it',
    async (template) => {
      const schema = await readSchema(template);

      expect(schema).toMatchObject({
        $schema: 'https://json-schema.org/draft/2020-12/schema',
        title: expect.any(String) as string,
        description: expect.any(String) as string,
        properties: { template: { const: template } },
      });
      expect(findFields(schema)).not.toHaveLength(0);
      expect(findFields(schema).filter(([, description = '']) => description === '')).toStrictEqual([]);
    },
  );

  it('names the longest file and the rules that wait for all others', async () => {
    const { description } = await readSchema(invoice.template);

    expect(description).toContain('at most 10000000 characters');
    expect(description).toContain('discount and shipping are checked only once all other fields are valid');
  });

  it('requires only the fields without a default', async () => {
    expect(await readSchema(invoice.template)).toMatchObject({ required: ['template', 'currency'] });
  });

  it('has the exit code and the message of an unknown template', async () => {
    expect(await run(['schema', 'other'])).toStrictEqual({
      exitCode: 5,
      output: '',
      error: `template: Unknown template "other". ${validTemplates}\n`,
    });
  });

  it.each([
    { fields: { currency: undefined } },
    { fields: { currency: 'usd' } },
    { fields: { template: 'invoice/wise-web/0002' } },
    { fields: { invoiceNo: '1' } },
    { fields: { settings: { banner: true } } },
    { fields: { settings: { rounding: 'up' } } },
    { fields: { items: {} } },
    { fields: { items: [{ price: '1' }] } },
    { fields: { items: [{ unitCost: 5 }] } },
    { fields: { discount: '-1' } },
    { fields: { taxRate: '1e3' } },
    { fields: { issueDate: '2026-02-29' } },
    { fields: { terms: null } },
    { fields: { logo: 'https://example.com/logo.png' } },
  ])('rejects $fields like the validation', async ({ fields }) => {
    const text = JSON.stringify({ ...invoice, ...fields });
    const { exitCode } = await validate(text);

    expect(await isValidByJsonSchema(text)).toBe(false);
    expect(exitCode).not.toBe(0);
  });

  it.each([
    { field: 'terms', value: '\0', described: 'control characters' },
    { field: 'logo', value: 'data:image/png;base64,AAAA', described: 'the file is complete' },
    { field: 'discount', value: '1', described: 'not larger than the subtotal' },
    { field: 'shipping', value: '0.001', described: 'no more decimals than the currency' },
  ])('describes the rule for $field that JSON Schema cannot express', async ({ field, value, described }) => {
    const text = JSON.stringify({ ...invoice, [field]: value });
    const schema = await readSchema(invoice.template);
    const { exitCode } = await validate(text);

    expect(await isValidByJsonSchema(text)).toBe(true);
    expect(exitCode).toBe(3);
    expect([schema.description, schema.properties?.[field]?.description].join(' ')).toContain(described);
  });
});

async function isValidByJsonSchema(text: string): Promise<boolean> {
  // The pattern beside the format checks the dates.
  const ajv = new Ajv2020({ formats: { date: true } });
  return ajv.validate(await readSchema(invoice.template), JSON.parse(text));
}

function readInvoice(): Uint8Array {
  return encode(JSON.stringify({ ...invoice, invoiceNumber: 'INV-1' }));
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

  it('takes the original font on request, and the bundled one only where it is missing', async () => {
    const renderPdf = vi.fn<CliContext['renderPdf']>().mockResolvedValue(pdf);
    const { exitCode } = await run(['render', '--original-fonts', 'invoice.json', 'invoice.pdf'], {
      readFile: readInvoice,
      renderPdf,
    });

    expect(exitCode).toBe(0);
    expect(renderPdf.mock.lastCall?.[0]).toMatch(/family: "Arial"; font-weight: 400; src: local\("Arial"\), url/);
  });

  it('writes no file for invalid input', async () => {
    const writeFile = vi.fn<CliContext['writeFile']>();
    const outcome = await run(['render', 'invoice.json', 'invoice.pdf'], { readFile: () => encode('{}'), writeFile });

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
      error: 'document: The file is longer than 10000000 characters\n',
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
    expect(output).toMatch(/Exit codes:\n {2}0 .+\n {2}2 .+\n {2}3 .+\n {2}4 .+\n {2}5 .+\n$/);
    expect(error).toBe('');
  });
});

describe('usage errors', () => {
  it.each([
    { args: [], message: 'Missing command.' },
    { args: ['lst'], message: 'Unknown command: lst' },
    { args: ['list', 'invoice', '--all'], message: 'Unexpected argument: invoice --all' },
    { args: ['help', 'list'], message: 'Unexpected argument: list' },
    { args: ['schema'], message: 'Missing template.' },
    { args: ['validate', '--json'], message: 'Missing file.' },
    { args: ['validate', 'one.json', '--jsn'], message: 'Unexpected argument: --jsn' },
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
