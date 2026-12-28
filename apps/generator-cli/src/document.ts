import { type Failure, fillDocument, type FillOutcome, maxFileLength } from '@generator/core';

import { parseJson } from './parse-json';

type FillOptions = Parameters<typeof fillDocument>[1];

/** Fills the template that an input file names, or returns every problem of the file. */
export function fillFile(bytes: Uint8Array, options?: FillOptions): FillOutcome {
  let text: string;
  try {
    // The decoder drops the byte order mark that some Windows programs write and JSON does not allow.
    text = new TextDecoder('utf-8', { fatal: true }).decode(bytes);
  } catch {
    return rejectText('The file is not in UTF-8. Save it again with this encoding');
  }
  return fillText(text, options);
}

function fillText(text: string, options: FillOptions): FillOutcome {
  if (text.length > maxFileLength) {
    return rejectText(`The file is longer than ${String(maxFileLength)} characters`);
  }
  let document: unknown;
  try {
    document = parseJson(text);
  } catch (error) {
    return rejectText(`Not a JSON file: ${String(error)}`);
  }
  return fillDocument(document, options);
}

function rejectText(message: string): Failure {
  return { ok: false, reason: 'invalid-input', problems: [{ path: [], message }] };
}
