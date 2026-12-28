import { once } from 'node:events';
import { createServer, type IncomingMessage, type OutgoingHttpHeaders, type ServerResponse } from 'node:http';
import { type AddressInfo, isIP } from 'node:net';

import { maxFileLength } from '@generator/core';

import type { CliContext } from './context';
import { fillFile } from './document';
import { formatProblemsAsJson } from './format-problems';

/** Where the server listens and whom it answers. */
export interface ServerOptions {
  /** The address or name of this machine to listen on. */
  readonly host: string;
  /** With 0, the system chooses a free one. */
  readonly port: number;
  /** The web pages that may use the server, each as a browser names it, such as `https://example.com`. */
  readonly origins: ReadonlySet<string>;
  /** Milliseconds that a request may take to arrive. */
  readonly uploadTimeLimit?: number;
}

/** What the server uses to make a PDF. */
interface Surroundings {
  readonly renderPdf: CliContext['renderPdf'];
  /** Tells the person at the server why there is no PDF. The web page gets no detail of the machine. */
  readonly reportFailure: (error: unknown) => void;
}

/** A running server. */
export interface RenderServer {
  /** The address to enter in the web page. */
  readonly address: string;
  /** Whether only this machine can reach it. */
  readonly isLoopback: boolean;
  readonly stop: () => Promise<void>;
}

interface Answer {
  readonly status: number;
  readonly headers?: OutgoingHttpHeaders;
  readonly body?: string | Uint8Array;
}

/** Each document has a browser of its own, which takes a few hundred megabytes. */
const maxDocuments = 4;

/** No character takes more bytes for each of its UTF-16 units, so a larger file is too long without decoding it. */
const maxBytes = maxFileLength * 3;

const json = { 'Content-Type': 'application/json' };

/**
 * Starts a server that turns an input document into its PDF and keeps nothing. A web page of another origin gets no
 * answer, because any page that the user visits can send requests to this machine.
 */
export async function startRenderServer(options: ServerOptions, surroundings: Surroundings): Promise<RenderServer> {
  const { host, port, uploadTimeLimit = 30_000 } = options;
  const server = createServer(
    { requestTimeout: uploadTimeLimit, connectionsCheckingInterval: uploadTimeLimit },
    createRequestListener(options, surroundings),
  );
  server.listen(port, host);
  await once(server, 'listening');
  const { address, port: actualPort } = server.address() as AddressInfo;
  const isLoopback = address === '::1' || address.startsWith('127.');
  return {
    address: `http://${nameHost(host)}:${String(actualPort)}`,
    isLoopback,
    stop: async () => {
      server.close();
      server.closeAllConnections();
      await once(server, 'close');
    },
  };
}

function createRequestListener(
  { host, origins }: ServerOptions,
  surroundings: Surroundings,
): (request: IncomingMessage, response: ServerResponse) => void {
  const makePdf = limitDocuments((request) => answerWithPdf(request, surroundings));

  const respond = async (request: IncomingMessage, response: ServerResponse): Promise<void> => {
    const { origin = '' } = request.headers;
    const isAllowed = isOwnHost(request.headers.host, host) && origins.has(origin);
    const { status, headers, body } = isAllowed ? await answer(request, makePdf) : refuseCaller();
    response.writeHead(status, {
      'Cache-Control': 'no-store',
      'X-Content-Type-Options': 'nosniff',
      Vary: 'Origin',
      ...(isAllowed && { 'Access-Control-Allow-Origin': origin }),
      ...headers,
    });
    response.end(body);
  };
  return (request, response) => {
    void respond(request, response);
  };
}

/**
 * A web page can point its own name at this machine and would then count as the same origin (DNS rebinding). The browser
 * still sends that name, while an address in numbers cannot be such a trick.
 */
function isOwnHost(header = '', ownName: string): boolean {
  const name = header.replace(/:\d+$/, '').toLowerCase();
  return name === 'localhost' || name === ownName.toLowerCase() || isIP(name.replaceAll(/^\[|\]$/g, '')) !== 0;
}

function refuseCaller(): Answer {
  return refuse(403, 'This server answers only the web pages that it was started for');
}

type Respond = (request: IncomingMessage) => Answer | Promise<Answer>;

function route(request: IncomingMessage, makePdf: Respond): ReturnType<Respond> {
  switch (`${request.method ?? ''} ${request.url ?? ''}`) {
    case 'GET /': {
      return { status: 200, headers: json, body: '{"service":"generator-render-server"}\n' };
    }
    case 'POST /pdf': {
      return makePdf(request);
    }
    case 'OPTIONS /pdf': {
      return allowUpload(request);
    }
    default: {
      return refuse(404, 'There is nothing at this address');
    }
  }
}

/** Unlike a rejection, which would end the process, a request that breaks off gets an answer that nobody receives. */
async function answer(request: IncomingMessage, makePdf: Respond): Promise<Answer> {
  try {
    return await route(request, makePdf);
  } catch {
    return refuse(400, 'The document did not arrive completely');
  }
}

/** Answers the question that a browser asks before it sends JSON to another origin. */
function allowUpload({ headers }: IncomingMessage): Answer {
  const asksForPrivateNetwork = headers['access-control-request-private-network'] === 'true';
  return {
    status: 204,
    headers: {
      'Access-Control-Allow-Methods': 'POST',
      'Access-Control-Allow-Headers': 'Content-Type',
      ...(asksForPrivateNetwork && { 'Access-Control-Allow-Private-Network': 'true' }),
    },
  };
}

/** Refuses a document while too many others are on their way, before it takes any memory. */
function limitDocuments(respond: Respond): Respond {
  let count = 0;
  return async (request) => {
    if (count >= maxDocuments) {
      return refuse(503, 'The server is busy with other documents. Try again in a moment');
    }
    count += 1;
    try {
      return await respond(request);
    } finally {
      count -= 1;
    }
  };
}

async function answerWithPdf(request: IncomingMessage, { renderPdf, reportFailure }: Surroundings): Promise<Answer> {
  // Also makes the browser ask first, because a form of a web page cannot send this type.
  if (!/^application\/json *(?:;|$)/i.test(request.headers['content-type'] ?? '')) {
    return refuse(415, 'Only a JSON document is accepted');
  }
  const bytes = await readBody(request);
  if (bytes.length > maxBytes) {
    return refuse(413, `The document is longer than ${String(maxFileLength)} characters`);
  }
  try {
    const outcome = fillFile(bytes, { fontSource: 'original' });
    return outcome.ok
      ? { status: 200, headers: { 'Content-Type': 'application/pdf' }, body: await renderPdf(outcome.html) }
      : { status: 422, headers: json, body: formatProblemsAsJson(outcome.problems) };
  } catch (error) {
    reportFailure(error);
    return refuse(500, 'The PDF could not be made. The window in which the server runs says why');
  }
}

/** Reads the body, or only as much of it as shows that it is too long. */
async function readBody(request: IncomingMessage): Promise<Uint8Array> {
  const chunks: Uint8Array[] = [];
  let size = 0;
  // The stream stays open, or the browser would get no answer. Node then drops the rest of the body.
  const arriving: AsyncIterable<Uint8Array> = request.iterator({ destroyOnReturn: false });
  for await (const chunk of arriving) {
    size += chunk.length;
    chunks.push(chunk);
    if (size > maxBytes) {
      break;
    }
  }
  return Buffer.concat(chunks);
}

function refuse(status: number, message: string): Answer {
  return { status, headers: json, body: formatProblemsAsJson([{ path: [], message }]) };
}

/** Writes the host as a part of a web address. The name of this machine also works for "all addresses". */
function nameHost(host: string): string {
  if (['127.0.0.1', '::1', '0.0.0.0', '::'].includes(host)) {
    return 'localhost';
  }
  return isIP(host) === 6 ? `[${host}]` : host;
}
