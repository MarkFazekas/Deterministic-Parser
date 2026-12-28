import { TestBed } from '@angular/core/testing';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { RenderServer } from './render-server';
import { ServerSetting } from './server-setting/server-setting';

const request = vi.fn<typeof fetch>();
const greeting = { service: 'generator-render-server' };

function answer(body: object): Promise<Response> {
  return Promise.resolve(Response.json(body));
}

beforeEach(() => {
  localStorage.clear();
  request.mockReset().mockImplementation(() => answer(greeting));
  vi.stubGlobal('fetch', request);
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

function forbid(): never {
  throw new DOMException('Forbidden', 'SecurityError');
}

/** Opens the start page with what the browser has stored. */
async function openSetting(): Promise<HTMLInputElement> {
  const fixture = TestBed.createComponent(ServerSetting);
  document.body.replaceChildren(fixture.nativeElement as HTMLElement);
  await fixture.whenStable();
  return document.querySelector('input')!;
}

function connect(field: HTMLInputElement, address: string): void {
  field.value = address;
  field.form?.dispatchEvent(new Event('submit', { cancelable: true }));
  TestBed.tick();
}

function removeButton(): HTMLButtonElement | null {
  return document.querySelector('button[type="button"]');
}

async function expectMessage(text: string): Promise<void> {
  await vi.waitFor(() => {
    TestBed.tick();
    expect(document.querySelector('[role="status"]')?.textContent).toContain(text);
  });
}

describe('the setting', () => {
  it('contacts nothing and stores nothing without an address', async () => {
    const field = await openSetting();
    connect(field, ' ');

    expect(request).not.toHaveBeenCalled();
    expect(removeButton()).toBeNull();
    expect(localStorage).toHaveLength(0);
  });

  it.each([
    { typed: ' localhost:4280 ', address: 'http://localhost:4280' },
    { typed: 'http://127.0.0.1:4280/pdf?x#y', address: 'http://127.0.0.1:4280' },
    { typed: 'https://pdf.example.com/', address: 'https://pdf.example.com' },
  ])('checks "$typed" at once and keeps only its address', async ({ typed, address }) => {
    connect(await openSetting(), typed);

    expect(document.querySelector('[role="status"]')?.textContent).toContain('Checking');
    await expectMessage('Connected.');
    expect(request).toHaveBeenCalledExactlyOnceWith(
      `${address}/`,
      expect.objectContaining({ credentials: 'omit', redirect: 'error', referrerPolicy: 'no-referrer' }),
    );
    expect(Object.entries(localStorage)).toStrictEqual([['render-server', address]]);
  });

  it.each(['ftp://localhost', 'http://', 'not an address', 'http:/localhost:4280', 'http:localhost'])(
    'refuses "%s"',
    async (typed) => {
      connect(await openSetting(), typed);

      await expectMessage('This is not an address');
      expect([request.mock.calls.length, localStorage.length]).toStrictEqual([0, 0]);
    },
  );

  it('checks a stored address again when the page opens', async () => {
    localStorage.setItem('render-server', 'http://localhost:4280');
    const field = await openSetting();

    expect(field.value).toBe('http://localhost:4280');
    await expectMessage('Connected.');
  });

  it.each([
    { name: 'refuses the connection', reply: () => Promise.reject(new TypeError('Failed to fetch')) },
    { name: 'is another program', reply: () => answer({ service: 'other' }) },
    { name: 'answers with nothing', reply: () => Promise.resolve(Response.json(null)) },
    { name: 'answers with a web page', reply: () => Promise.resolve(new Response('<h1>Hello</h1>')) },
  ])('says that a server cannot be reached that $name', async ({ reply }) => {
    request.mockImplementation(reply);
    connect(await openSetting(), 'localhost:4280');

    await expectMessage('This server cannot be reached.');
    // It is kept, because the server may just not run yet.
    expect(localStorage).toHaveLength(1);
  });

  it('forgets a removed address', async () => {
    const field = await openSetting();
    connect(field, 'localhost:4280');
    await expectMessage('Connected.');
    removeButton()?.click();
    TestBed.tick();

    expect([field.value, localStorage.length]).toStrictEqual(['', 0]);
    expect(document.querySelector('[role="status"]')?.textContent).toBe('');
    expect(document.activeElement).toBe(field);
  });

  it('ignores the late answer of an address that was changed', async () => {
    const late = Promise.withResolvers<Response>();
    request.mockReturnValueOnce(late.promise).mockRejectedValueOnce(new TypeError('Failed to fetch'));
    const field = await openSetting();
    connect(field, 'localhost:1');
    connect(field, 'localhost:2');
    await expectMessage('This server cannot be reached.');

    late.resolve(await answer(greeting));
    await new Promise((resolve) => {
      setTimeout(resolve, 0);
    });

    expect(TestBed.inject(RenderServer).status()).toBe('unreachable');
  });

  it('works until the page is closed in a browser that forbids the storage', async () => {
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(forbid);
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(forbid);
    vi.spyOn(Storage.prototype, 'removeItem').mockImplementation(forbid);
    connect(await openSetting(), 'localhost:4280');
    await expectMessage('Connected.');
    removeButton()?.click();

    expect(TestBed.inject(RenderServer).address()).toBe('');
  });
});

async function connectServer(): Promise<RenderServer> {
  const server = TestBed.inject(RenderServer);
  server.enter('localhost:4280');
  await vi.waitFor(() => {
    expect(server.status()).toBe('available');
  });
  return server;
}

it('ignores an older check that fails after a newer one', async () => {
  const server = TestBed.inject(RenderServer);
  const late = Promise.withResolvers<Response>();
  request.mockReturnValueOnce(late.promise);
  server.enter('localhost:4280');
  await server.check();
  late.reject(new DOMException('Too late', 'TimeoutError'));
  await new Promise((resolve) => {
    setTimeout(resolve, 0);
  });

  expect(server.status()).toBe('available');
});

describe('a PDF', () => {
  it('comes from the text of the document', async () => {
    const server = await connectServer();
    request.mockResolvedValue(new Response('the PDF'));
    const outcome = await server.makePdf('{}');

    expect(outcome.ok && (await outcome.pdf.text())).toBe('the PDF');
    expect(request).toHaveBeenLastCalledWith(
      'http://localhost:4280/pdf',
      expect.objectContaining({ method: 'POST', body: '{}', headers: { 'Content-Type': 'application/json' } }),
    );
  });

  it.each([
    { reply: Response.json({ problems: [{ path: [], message: 'Busy' }] }, { status: 503 }), reason: 'Busy.' },
    { reply: new Response('?', { status: 500 }), reason: 'The render server refused the document.' },
  ])('is missing because "$reason", and the server stays available', async ({ reply, reason }) => {
    const server = await connectServer();
    request.mockResolvedValue(reply);

    await expect(server.makePdf('{}')).resolves.toStrictEqual({ ok: false, reason });
    expect(server.status()).toBe('available');
  });

  it('is missing when the server has disappeared', async () => {
    const server = await connectServer();
    request.mockRejectedValue(new TypeError('Failed to fetch'));

    await expect(server.makePdf('{}')).resolves.toMatchObject({ reason: 'The render server did not answer.' });
    expect(server.status()).toBe('unreachable');
  });

  it('that fails after the user removed the server changes nothing', async () => {
    const server = await connectServer();
    request.mockRejectedValue(new TypeError('Failed to fetch'));
    const outcome = server.makePdf('{}');
    server.remove();
    await outcome;

    expect(server.status()).toBe('none');
  });
});
