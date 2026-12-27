import { checkDocument, maxFileLength } from '@generator/core/check-document';

import type { OfferedTemplate } from '../offered-template';
import { describeProblems } from './describe-problems';
import type { Refusal } from './refusal/refusal';

/** A valid document and the address of its template, or why the file cannot be loaded. */
export type FileReading =
  | { readonly ok: true; readonly path: string; readonly document: unknown }
  | { readonly ok: false; readonly refusal: Refusal };

/** No character takes more bytes for each of its UTF-16 units, so a larger file is too long without reading it. */
const maxBytes = maxFileLength * 3;

/** Longer than any name of a template. */
const maxNameLength = 80;

/** Reads a saved document and checks it with the template that it names. */
export async function readDocumentFile(file: File, templates: readonly OfferedTemplate[]): Promise<FileReading> {
  const text = file.size > maxBytes ? undefined : await orUndefined(file.text());
  if (file.size > maxBytes || (text !== undefined && text.length > maxFileLength)) {
    return refuse(file, 'It is too large for a saved document.');
  }
  if (text === undefined) {
    return refuse(file, 'Your browser could not read it. Choose it again.');
  }
  const document = parse(text);
  const name = readTemplateName(document);
  if (name === undefined) {
    return refuse(file, 'It is damaged, or it is not a document saved here.');
  }
  const template = templates.find(({ path }) => path === name);
  return template === undefined
    ? refuse(file, `It needs the template “${name.slice(0, maxNameLength)}”, which is not available here.`)
    : check(file, document, template);
}

async function check(file: File, document: unknown, { path, loadForm }: OfferedTemplate): Promise<FileReading> {
  const form = await orUndefined(loadForm());
  if (form === undefined) {
    return refuse(file, 'The form for it could not be downloaded. Check your connection and try again.');
  }
  const outcome = checkDocument(form.template, document);
  return outcome.ok
    ? { ok: true, path, document }
    : refuse(file, 'Correct this in the file first:', describeProblems(form.labels, outcome.problems));
}

function refuse({ name }: File, reason: string, details: readonly string[] = []): FileReading {
  return { ok: false, refusal: { message: `“${name}” was not loaded. ${reason}`, details } };
}

function parse(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    return undefined;
  }
}

function readTemplateName(document: unknown): string | undefined {
  const name = (document as { readonly template?: unknown } | null | undefined)?.template;
  return typeof name === 'string' ? name : undefined;
}

async function orUndefined<Value>(promise: Promise<Value>): Promise<Value | undefined> {
  try {
    return await promise;
  } catch {
    return undefined;
  }
}
