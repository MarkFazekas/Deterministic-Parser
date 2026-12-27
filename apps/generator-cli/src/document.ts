import { type Failure, fillDocument, type FillOutcome, maxFileLength } from '@generator/core';

import { parseJson } from './parse-json';

/** Fills the template that the text of an input file names, or returns every problem of the text. */
export function fillText(text: string, options?: Parameters<typeof fillDocument>[1]): FillOutcome {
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
