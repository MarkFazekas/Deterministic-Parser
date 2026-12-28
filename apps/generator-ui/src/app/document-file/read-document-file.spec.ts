import type { Template } from '@generator/shared';
import { describe, expect, it, vi } from 'vitest';
import * as z from 'zod';

import { type FormLoader, offerTemplates, type TemplateForm } from '../offered-template';
import { type FileReading, readDocumentFile } from './read-document-file';

const template: Template = {
  id: { documentType: 'invoice', name: 'example', version: '0001' },
  inputSchema: z.strictObject({
    template: z.string(),
    texts: z.array(z.string({ error: 'Must be text' })).max(9, { error: 'Must be short' }),
  }),
  body: '',
  styles: '',
  fonts: [],
  present: () => ({ title: 'Example', values: {} }),
};
const form: TemplateForm = { page: vi.fn<() => never>(), template, labels: { texts: 'Texts', 'texts[]': 'Text' } };
const loadForm = vi.fn<FormLoader>().mockResolvedValue(form);
const templates = offerTemplates({ 'invoice/other/0001': vi.fn<FormLoader>(), 'invoice/example/0001': loadForm });

function read(text: string): Promise<FileReading> {
  return readDocumentFile(new File([text], 'march.json'), templates);
}

function readTexts(texts: readonly unknown[]): Promise<FileReading> {
  return read(JSON.stringify({ template: 'invoice/example/0001', texts }));
}

function refusal(reason: string, details: readonly string[] = []): FileReading {
  return { ok: false, refusal: { message: `“march.json” was not loaded. ${reason}`, details } };
}

it('returns a valid document and where its template opens', async () => {
  await expect(readTexts(['a'])).resolves.toStrictEqual({
    ok: true,
    path: 'invoice/example/0001',
    document: { template: 'invoice/example/0001', texts: ['a'] },
  });
});

describe('a file that cannot be loaded', () => {
  it.each(['', '{', 'null', '7', '[]', '{}', '{ "template": 1 }'])(
    'is no saved document with the text %j',
    async (text) => {
      await expect(read(text)).resolves.toStrictEqual(refusal('It is damaged, or it is not a document saved here.'));
    },
  );

  it.each(['invoice/new/0001', 'constructor'])('needs the unknown template %s', async (name) => {
    await expect(read(JSON.stringify({ template: name }))).resolves.toStrictEqual(
      refusal(`It needs the template “${name}”, which is not available here.`),
    );
  });

  it('needs a template that is not published', async () => {
    await expect(read('{ "template": "transaction-statement/card-payment/0001" }')).resolves.toStrictEqual(
      refusal(
        'It needs the template “transaction-statement/card-payment/0001”, which works only when you run the Document ' +
          'Generator on your own computer.',
      ),
    );
  });

  it('is longer than the CLI accepts', async () => {
    await expect(read(' '.repeat(10_000_001))).resolves.toStrictEqual(refusal('It is too large for a saved document.'));
  });

  it('is not even read when it is much larger', async () => {
    const file = new File([], 'march.json');
    vi.spyOn(file, 'size', 'get').mockReturnValue(30_000_001);
    const readBytes = vi.spyOn(file, 'arrayBuffer');

    await expect(readDocumentFile(file, templates)).resolves.toStrictEqual(
      refusal('It is too large for a saved document.'),
    );
    expect(readBytes).not.toHaveBeenCalled();
  });

  it('has disappeared since it was chosen', async () => {
    const file = new File([], 'march.json');
    vi.spyOn(file, 'arrayBuffer').mockRejectedValue(new Error('deleted'));

    await expect(readDocumentFile(file, templates)).resolves.toStrictEqual(
      refusal('Your browser could not read it. Choose it again.'),
    );
  });

  it('is not in UTF-8, so its letters would be lost', async () => {
    const json = JSON.stringify({ template: 'invoice/example/0001', texts: ['Café'] });
    // Latin-1 has one byte for each of these characters.
    const latin1 = Uint8Array.from(json, (character) => character.codePointAt(0) ?? 0);

    await expect(readDocumentFile(new File([latin1], 'march.json'), templates)).resolves.toStrictEqual(
      refusal('Its text is not in UTF-8. Save the file again with the encoding UTF-8.'),
    );
  });

  it('has a form that cannot be downloaded', async () => {
    loadForm.mockRejectedValueOnce(new Error('offline'));

    await expect(readTexts([])).resolves.toStrictEqual(
      refusal('The form for it could not be downloaded. Check your connection and try again.'),
    );
  });

  it('has invalid data, of which it names the first five problems', async () => {
    await expect(readTexts([1, '', 2])).resolves.toStrictEqual(
      refusal('Correct this in the file first:', ['Text 1: Must be text', 'Text 3: Must be text']),
    );
    await expect(readTexts([1, 2, 3, 4, 5, 6, 7])).resolves.toMatchObject({
      refusal: {
        details: [...[1, 2, 3, 4, 5].map((position) => `Text ${String(position)}: Must be text`), 'And 2 more.'],
      },
    });
  });
});
