import { once } from 'node:events';
import { type IncomingMessage, type OutgoingHttpHeaders, request as openRequest } from 'node:http';
import { connect } from 'node:net';
import { text as readText } from 'node:stream/consumers';

import { describe, expect, it, onTestFinished, vi } from 'vitest';

import { runCli } from './cli';
import type { CliContext } from './context';
import { startRenderServer } from './render-server';

const page = 'https://markfazekas.github.io';
const invoice = JSON.stringify({ template: 'invoice/wise-web/0001', currency: 'USD', invoiceNumber: 'INV-1' });
const pdf = 'the PDF';

const renderPdf = vi.fn<CliContext['renderPdf']>();

interface RunningServer {
  readonly address: URL;
  readonly output: string[];
  readonly errors: string[];
  readonly stop: () => Promise<number>;
}

/** Runs `serve` on a free port until the end of the test. */
async function serve(...options: string[]): Promise<RunningServer> {
  renderPdf.mockReset().mockResolvedValue(new TextEncoder().encode(pdf));
  const output: string[] = [];
  const errors: string[] = [];
  const stopped = Promise.withResolvers<undefined>();
  const exitCode = runCli(['serve', '--port', '0', ...options], {
    templates: [],
    readFile: vi.fn<CliContext['readFile']>(),
    writeFile: vi.fn<CliContext['writeFile']>(),
    renderPdf,
    untilStopped: () => stopped.promise,
    writeOutput: (text) => {
      output.push(text);
    },
    writeError: (text) => {
      errors.push(text);
    },
  });
  const stop = (): Promise<number> => {
    stopped.resolve(undefined);
    return exitCode;
  };
  onTestFinished(async () => {
    await stop();
  });
  await vi.waitFor(() => {
    expect(output).toHaveLength(2);
  });
  renderPdf.mockClear();
  return { address: new URL(/http:\S+/.exec(output[0]!)![0]), output, errors, stop };
}

interface Message {
  readonly headers?: OutgoingHttpHeaders;
  readonly body?: string | Uint8Array;
}

interface Reply {
  readonly status: number | undefined;
  readonly headers: IncomingMessage['headers'];
  readonly body: string;
}

/** Sends a request with exactly these headers, which `fetch` would not do. */
async function send(
  address: URL,
  method: string,
  path: string,
  { headers = {}, body = '' }: Message = {},
): Promise<Reply> {
  const request = openRequest(new URL(path, address), { method, headers: { origin: page, ...headers } });
  request.end(body);
  const [response] = (await once(request, 'response')) as [IncomingMessage];
  return { status: response.statusCode, headers: response.headers, body: await readText(response) };
}

function post(address: URL, { headers = {}, body = invoice }: Message = {}): Promise<Reply> {
  return send(address, 'POST', '/pdf', { body, headers: { 'content-type': 'application/json', ...headers } });
}

function message(text: string): string {
  return `${JSON.stringify({ problems: [{ path: [], message: text }] })}\n`;
}

const refusal = message('This server answers only the web pages that it was started for');

describe('starting', () => {
  it('prints the address and runs until the user stops it', async () => {
    const { address, output, errors, stop } = await serve();

    expect(output.join('')).toMatch(/^The render server runs at http:\/\/localhost:\d+\nEnter this address .+\n$/);
    expect(errors).toStrictEqual([]);
    await expect(stop()).resolves.toBe(0);
    // By its code, because the message is empty where localhost stands for two addresses.
    await expect(send(address, 'GET', '/')).rejects.toMatchObject({ code: 'ECONNREFUSED' });
  });

  it('listens on this machine only, unless told otherwise', async () => {
    const { address } = await serve();
    // Every address that starts with 127 is this machine, but only one is listened on.
    const socket = connect(Number(address.port), '127.0.0.2');

    await expect(once(socket, 'connect')).rejects.toThrow('ECONNREFUSED');
  });

  it.each([
    { host: 'localhost', shown: 'localhost' },
    { host: '127.0.0.2', shown: '127.0.0.2' },
    { host: '0:0:0:0:0:0:0:1', shown: '[::1]' },
  ])('listens at $host of this machine without a warning', async ({ host, shown }) => {
    const { address, errors } = await serve('--host', host);

    expect(address.hostname).toBe(shown);
    expect(errors).toStrictEqual([]);
    await expect(post(address)).resolves.toMatchObject({ status: 200 });
  });

  it.each([
    { host: '0.0.0.0', shown: 'localhost' },
    { host: '::', shown: 'localhost' },
  ])('warns when other machines can reach it at $host', async ({ host, shown }) => {
    const { address, errors } = await serve('--host', host);

    expect(address.hostname).toBe(shown);
    expect(errors.join('')).toMatch(/^Warning: other machines can reach this server\./);
  });

  it.each([
    { args: ['--port', '65536'], error: 'Not a port: 65536' },
    { args: ['--host='], error: 'Missing address after --host.' },
    { args: ['--port', 'x'], error: 'Not a port: x' },
    { args: ['--origin', 'example.com'], error: 'Not the address of a web page, such as https://example.com' },
    { args: ['--origin', 'file:///page.html'], error: 'Not the address of a web page' },
    { args: ['--verbose'], error: "Unknown option '--verbose'" },
    { args: ['now'], error: "Unexpected argument 'now'" },
    { args: ['--host', '192.0.2.1'], error: 'Cannot start the server: Error: listen EADDRNOTAVAIL' },
  ])('refuses $args', async ({ args, error }) => {
    const writeError = vi.fn<CliContext['writeError']>();
    const exitCode = await runCli(['serve', ...args], {
      templates: [],
      readFile: vi.fn<CliContext['readFile']>(),
      writeFile: vi.fn<CliContext['writeFile']>(),
      renderPdf: vi.fn<CliContext['renderPdf']>(),
      untilStopped: () => Promise.resolve(),
      writeOutput: vi.fn<CliContext['writeOutput']>(),
      writeError,
    });

    expect(exitCode).toBe(2);
    expect(writeError.mock.calls.join('')).toContain(error);
  });

  it('fails at once when no browser can make a PDF', async () => {
    const writeError = vi.fn<CliContext['writeError']>();
    const exitCode = await runCli(['serve'], {
      templates: [],
      readFile: vi.fn<CliContext['readFile']>(),
      writeFile: vi.fn<CliContext['writeFile']>(),
      renderPdf: () => Promise.reject(new Error('no browser')),
      untilStopped: () => Promise.resolve(),
      writeOutput: vi.fn<CliContext['writeOutput']>(),
      writeError,
    });

    expect(exitCode).toBe(4);
    expect(writeError.mock.calls).toStrictEqual([['Cannot make the PDF: Error: no browser\n']]);
  });
});

describe('an allowed web page', () => {
  it('sees that the server answers', async () => {
    const { address } = await serve();
    const { status, headers, body } = await send(address, 'GET', '/');

    expect([status, body]).toStrictEqual([200, '{"service":"generator-render-server"}\n']);
    expect(headers).toMatchObject({ 'access-control-allow-origin': page, vary: 'Origin' });
  });

  it('gets the PDF of a document, which nobody keeps or writes down', async () => {
    const { address, output, errors } = await serve();
    const { status, headers, body } = await post(address);

    expect([status, body]).toStrictEqual([200, pdf]);
    expect(headers).toMatchObject({
      'content-type': 'application/pdf',
      'cache-control': 'no-store',
      'x-content-type-options': 'nosniff',
      'access-control-allow-origin': page,
    });
    expect(renderPdf.mock.calls).toStrictEqual([[expect.stringMatching(/local\("Arial"\)[^]*INV-1/)]]);
    expect([output.length, errors.length]).toStrictEqual([2, 0]);
  });

  it('may ask before it sends a document, also across the border of a private network', async () => {
    const { address } = await serve();
    const plain = await send(address, 'OPTIONS', '/pdf');
    const local = await send(address, 'OPTIONS', '/pdf', {
      headers: { 'access-control-request-private-network': 'true' },
    });

    expect([plain.status, plain.body]).toStrictEqual([204, '']);
    expect(plain.headers).toMatchObject({
      'access-control-allow-origin': page,
      'access-control-allow-methods': 'POST',
      'access-control-allow-headers': 'Content-Type',
    });
    expect(plain.headers).not.toHaveProperty('access-control-allow-private-network');
    expect(local.headers).toMatchObject({ 'access-control-allow-private-network': 'true' });
  });

  it.each(['http://localhost:4200', 'https://forms.example.com', 'https://192.0.2.7:8080'])(
    'can be at %s',
    async (origin) => {
      const { address } = await serve(
        '--origin',
        'https://forms.example.com/generator/#/',
        '--origin',
        'https://192.0.2.7:8080',
      );
      const { status, headers } = await post(address, { headers: { origin } });

      expect([status, headers['access-control-allow-origin']]).toStrictEqual([200, origin]);
    },
  );
});

describe('any other caller', () => {
  it.each([
    'https://evil.example.com',
    page.replace('https', 'http'),
    'https://markfazekas.github.io.example.com',
    'https://markfazekas.github.io:444',
    'http://localhost:4201',
    'null',
    '',
  ])('from the origin "%s" gets nothing', async (origin) => {
    const { address } = await serve();
    const replies = [
      await send(address, 'GET', '/', { headers: { origin } }),
      await send(address, 'OPTIONS', '/pdf', { headers: { origin, 'access-control-request-private-network': 'true' } }),
      await post(address, { headers: { origin } }),
    ];

    for (const { status, headers, body } of replies) {
      expect([status, body]).toStrictEqual([403, refusal]);
      expect(Object.keys(headers).filter((name) => name.startsWith('access-control'))).toStrictEqual([]);
    }
    expect(renderPdf).not.toHaveBeenCalled();
  });

  it.each(['rebound.example.com', 'rebound.example.com:4280', 'localhost.example.com', '127.0.0.1.example.com'])(
    'that reaches the server under the name "%s" gets nothing',
    async (host) => {
      const { address } = await serve();
      const { status } = await post(address, { headers: { host } });

      expect(status).toBe(403);
      expect(renderPdf).not.toHaveBeenCalled();
    },
  );

  it.each(['localhost', 'LOCALHOST:4280', '127.0.0.1:4280', '[::1]:4280', '192.0.2.7'])(
    'is no longer another one under the name "%s"',
    async (host) => {
      const { address } = await serve();

      await expect(post(address, { headers: { host } })).resolves.toMatchObject({ status: 200 });
    },
  );
});

describe('a document', () => {
  it('that is invalid comes back with its problems', async () => {
    const { address } = await serve();
    const { status, body } = await post(address, {
      body: '{ "template": "invoice/wise-web/0001", "currency": "usd" }',
    });

    expect(status).toBe(422);
    expect(JSON.parse(body)).toStrictEqual({
      problems: [{ path: ['currency'], message: 'Must be the code of a supported currency, such as "USD"' }],
    });
  });

  it.each(['text/html', 'text/plain', 'application/json-patch', undefined])(
    'of the type %s is refused, so HTML never gets to the browser',
    async (type) => {
      const { address } = await serve();
      const headers = type === undefined ? {} : { 'content-type': type };
      const { status, body } = await send(address, 'POST', '/pdf', { headers, body: '<h1>Hello</h1>' });

      expect([status, body]).toStrictEqual([415, message('Only a JSON document is accepted')]);
    },
  );

  it('that is HTML under the name of JSON is refused', async () => {
    const { address } = await serve();
    const { status, body } = await post(address, { body: '<h1>Hello</h1>' });

    expect(status).toBe(422);
    expect(body).toContain('Not a JSON file');
    expect(renderPdf).not.toHaveBeenCalled();
  });

  it('has room for a logo of 5 MB in Base64', async () => {
    const { address } = await serve();
    const terms = 'x'.repeat((5 * 1024 * 1024 * 4) / 3);
    const body = `{ "terms": "${terms}", ${invoice.slice(1)}`;

    await expect(post(address, { body })).resolves.toMatchObject({ status: 200 });
  });

  it.each([
    { size: 10_000_001, status: 422 },
    { size: 30_000_001, status: 413 },
  ])('of $size bytes is too long', async ({ size, status }) => {
    const { address } = await serve();
    const reply = await post(address, { body: new Uint8Array(size).fill(0x20) });

    expect(reply.status).toBe(status);
    expect(reply.body).toContain('longer than 10000000 characters');
  });

  it('that arrives too slowly is given up', async () => {
    const reportFailure = vi.fn<(error: unknown) => void>();
    const { address, stop } = await startRenderServer(
      { host: '127.0.0.1', port: 0, origins: new Set([page]), uploadTimeLimit: 100 },
      { renderPdf, reportFailure },
    );
    onTestFinished(stop);
    const request = openRequest(new URL('/pdf', address), {
      method: 'POST',
      headers: { origin: page, 'content-type': 'application/json', 'content-length': 100 },
    });
    request.write('{');
    const [response] = (await once(request, 'response')) as [IncomingMessage];

    expect(response.statusCode).toBe(408);
    expect(reportFailure).not.toHaveBeenCalled();
  });

  it('that breaks off does not stop the server', async () => {
    const { address } = await serve();
    const request = openRequest(new URL('/pdf', address), {
      method: 'POST',
      headers: { origin: page, 'content-type': 'application/json', 'content-length': 100 },
    });
    request.write('{');
    await once(request, 'socket');
    request.on('error', vi.fn<() => void>());
    await send(address, 'GET', '/');
    request.destroy();

    await expect(post(address)).resolves.toMatchObject({ status: 200 });
  });

  it('that cannot be printed says no detail of the machine to the page, but to the person at the server', async () => {
    const { address, errors } = await serve();
    renderPdf.mockRejectedValue(new Error('no file /home/someone/browser'));
    const { status, body } = await post(address);

    expect([status, body]).toStrictEqual([
      500,
      message('The PDF could not be made. The window in which the server runs says why'),
    ]);
    expect(errors).toStrictEqual(['Cannot make the PDF: Error: no file /home/someone/browser\n']);
  });

  it('is refused while four others are being made, and accepted again later', async () => {
    const { address } = await serve();
    const finished = Promise.withResolvers<Uint8Array>();
    renderPdf.mockReturnValue(finished.promise);
    const others = [post(address), post(address), post(address), post(address)];
    await vi.waitFor(() => {
      expect(renderPdf).toHaveBeenCalledTimes(4);
    });

    const { status, body } = await post(address);
    expect([status, body]).toStrictEqual([
      503,
      message('The server is busy with other documents. Try again in a moment'),
    ]);

    finished.resolve(new Uint8Array());
    const replies = await Promise.all(others);
    expect(replies.map((reply) => reply.status)).toStrictEqual([200, 200, 200, 200]);
    await expect(post(address)).resolves.toMatchObject({ status: 200 });
  });

  it('is accepted at one address only', async () => {
    const { address } = await serve();

    await expect(send(address, 'POST', '/')).resolves.toMatchObject({ status: 404 });
    await expect(send(address, 'GET', '/pdf')).resolves.toMatchObject({ status: 404 });
  });
});
