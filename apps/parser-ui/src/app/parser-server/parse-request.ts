import { isParseResult, type ParseResult } from './parse-result';
import type { components } from './service-api';

/** The answer of the parser and its exact text, or why there is none. */
export type ParseOutcome =
  | { readonly ok: true; readonly answer: ParseResult; readonly json: string }
  | { readonly ok: false; readonly reason: string };

/** Nothing about the user or the page goes along, and no other server can take the place of this one. */
export const privateRequest: RequestInit = {
  cache: 'no-store',
  credentials: 'omit',
  redirect: 'error',
  referrerPolicy: 'no-referrer',
};

/** Sends a PDF to the service at an address. Fails when no whole answer arrives. */
export async function requestParse(address: string, pdf: Blob, signal: AbortSignal): Promise<ParseOutcome> {
  const response = await fetch(`${address}/parse`, {
    ...privateRequest,
    method: 'POST',
    headers: { 'Content-Type': 'application/pdf' },
    body: pdf,
    signal,
  });
  const json = await response.text();
  const answer = parseJson(json);
  // Not by the HTTP status, because a PDF over the size limit has that of an error, but a result like every other.
  return isParseResult(answer) ? { ok: true, answer, json } : { ok: false, reason: readReason(answer, response) };
}

function readReason(answer: unknown, { ok, status }: Response): string {
  const detail: unknown = (answer as Partial<components['schemas']['Refusal']> | null | undefined)?.detail;
  if (typeof detail === 'string') {
    return `${detail}.`;
  }
  return ok
    ? 'The server gave an answer that this page does not understand.'
    : `The server answered with the error ${String(status)}.`;
}

/** The value of a text, or nothing if it is not JSON, like some errors of the service. */
function parseJson(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    return undefined;
  }
}
