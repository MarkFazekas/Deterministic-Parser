import { describeInput, fillDocument, listTemplates } from '@generator/core';
import type { Template } from '@generator/shared';
import { expect, it, vi } from 'vitest';

import { runCli } from './cli';
import type { CliContext } from './context';

// A document that has nothing in common with an invoice, registered for this test only.
vi.mock('../../../libs/generator/core/src/lib/templates', async (importOriginal) => {
  const z = await import('zod');
  const { templates } = await importOriginal<{ templates: readonly Template[] }>();
  const inputSchema = z.strictObject({
    template: z.literal('terms-of-service/example/0001'),
    heading: z.string(),
    paragraphs: z.array(z.string()),
  });
  const termsOfService: Template<{ heading: string; paragraphs: string[] }> = {
    id: { documentType: 'terms-of-service', name: 'example', version: '0001' },
    inputSchema,
    body: '<h1>{{ heading }}</h1>{% for paragraph in paragraphs %}<p>{{ paragraph }}</p>{% endfor %}\n',
    styles: '',
    fonts: [],
    present: ({ heading, paragraphs }) => ({ title: heading, values: { heading, paragraphs } }),
  };
  return { templates: [...templates, termsOfService] };
});

const template = 'terms-of-service/example/0001';
const document = { template, heading: 'Terms', paragraphs: ['Be kind.', 'Pay <nothing>.'] };
const body = '<h1>Terms</h1><p>Be kind.</p><p>Pay &lt;nothing&gt;.</p>';

const renderPdf = vi.fn<CliContext['renderPdf']>().mockResolvedValue(new Uint8Array());

async function run(...args: string[]): Promise<{ exitCode: number; output: string; error: string }> {
  let output = '';
  let error = '';
  const exitCode = await runCli(args, {
    templates: listTemplates(),
    readFile: () => new TextEncoder().encode(JSON.stringify(document)),
    writeFile: () => undefined,
    renderPdf,
    untilStopped: () => Promise.resolve(),
    writeOutput: (text) => (output += text),
    writeError: (text) => (error += text),
  });
  return { exitCode, output, error };
}

it('is described and filled by the core', () => {
  expect(describeInput(template)).toMatchObject({
    ok: true,
    jsonSchema: { required: ['template', 'heading', 'paragraphs'] },
  });
  expect(fillDocument(document)).toMatchObject({ ok: true, html: expect.stringContaining(body) as string });
  expect(fillDocument({ ...document, items: [] })).toMatchObject({
    ok: false,
    problems: [{ path: ['items'], message: 'Unknown field' }],
  });
});

it('is listed, described, validated and filled by the CLI', async () => {
  expect(await run('list')).toMatchObject({
    exitCode: 0,
    output: expect.stringContaining(`\n${template}\n`) as string,
  });
  expect(await run('schema', template)).toMatchObject({
    exitCode: 0,
    output: expect.stringContaining(template) as string,
  });
  expect(await run('validate', 'terms.json')).toStrictEqual({ exitCode: 0, output: '', error: '' });
  expect(await run('fill', 'terms.json')).toMatchObject({
    exitCode: 0,
    output: expect.stringContaining(body) as string,
  });
});

it('becomes a PDF of the filled document', async () => {
  expect(await run('render', 'terms.json', 'terms.pdf')).toStrictEqual({ exitCode: 0, output: '', error: '' });
  expect(renderPdf.mock.calls).toStrictEqual([[expect.stringContaining(body)]]);
});
