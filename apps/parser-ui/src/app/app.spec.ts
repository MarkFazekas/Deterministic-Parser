import { TestBed } from '@angular/core/testing';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { App } from './app';

// What needs an answer that a real service cannot be made to give, or a browser that behaves differently. Everything
// else is tested in a browser with a real service.

const request = vi.fn<typeof fetch>();
const greeting = { service: 'deterministic-parser' };
const unknownLayout = { status: 'unknown_layout', schema_version: null, data: null, warnings: [] };

/** Answers the check with the greeting, and an upload with something else. */
function serve(reply: () => Response | Promise<Response>): void {
  request.mockImplementation((url) =>
    Promise.resolve((url as string).endsWith('/parse') ? reply() : Response.json(greeting)),
  );
}

/** A request that nobody answers, so it ends only when the page gives it up. */
const neverAnswer: typeof fetch = (_url, options) =>
  new Promise((_, reject) => {
    options?.signal?.addEventListener('abort', () => {
      reject(new DOMException('Given up', 'AbortError'));
    });
  });

beforeEach(() => {
  localStorage.clear();
  request.mockReset();
  serve(() => Response.json(unknownLayout));
  vi.stubGlobal('fetch', request);
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

async function openPage(): Promise<void> {
  const fixture = TestBed.createComponent(App);
  document.body.replaceChildren(fixture.nativeElement as HTMLElement);
  await fixture.whenStable();
}

function connect(address: string): void {
  const field = document.querySelector<HTMLInputElement>('#server-address')!;
  field.value = address;
  field.form?.dispatchEvent(new Event('submit', { cancelable: true }));
  TestBed.tick();
}

/** The Remove button, which is there only with an address. */
function removeButton(): HTMLButtonElement | null {
  return document.querySelector('form button[type="button"]');
}

function serverStatus(): string {
  return document.querySelector('#server-status')?.textContent ?? '';
}

function report(): string {
  return document.querySelector('.report')?.textContent ?? '';
}

async function expectText(read: () => string, text: string): Promise<void> {
  await vi.waitFor(() => {
    TestBed.tick();
    expect(read()).toContain(text);
  });
}

/** Time for what the page must not do, or for a PDF to get as far as the check that it waits for. */
async function waitBriefly(): Promise<void> {
  await new Promise((resolve) => {
    setTimeout(resolve, 20);
  });
}

async function openConnected(address = 'localhost:4281'): Promise<void> {
  await openPage();
  connect(address);
  await expectText(serverStatus, 'Connected.');
}

function choose(...files: readonly File[]): void {
  const picker = document.querySelector<HTMLInputElement>('input[type="file"]')!;
  Object.defineProperty(picker, 'files', { value: files, configurable: true });
  picker.dispatchEvent(new Event('change'));
  TestBed.tick();
}

function createPdf(name = 'march.pdf'): File {
  return new File(['%PDF'], name);
}

/** Sends a drag event with the files that it carries; an empty list is a drag of something else, such as text. */
function drag(type: string, files: readonly File[]): Event {
  const event = new Event(type, { bubbles: true, cancelable: true });
  Object.assign(event, { dataTransfer: { types: [files.length > 0 ? 'Files' : 'text/plain'], files } });
  document.body.dispatchEvent(event);
  TestBed.tick();
  return event;
}

function isMarked(): boolean {
  return document.querySelector('.dragging') !== null;
}

function countUploads(): number {
  return request.mock.calls.filter(([url]) => (url as string).endsWith('/parse')).length;
}

function forbid(): never {
  throw new DOMException('Forbidden', 'SecurityError');
}

describe('the address', () => {
  it('is not stored and nothing is contacted while it is empty', async () => {
    await openPage();
    connect(' ');

    expect(request).not.toHaveBeenCalled();
    expect(removeButton()).toBeNull();
    expect(localStorage).toHaveLength(0);
  });

  it.each([
    { typed: ' localhost:4281 ', address: 'http://localhost:4281' },
    { typed: 'http://127.0.0.1:4281/parse?x#y', address: 'http://127.0.0.1:4281' },
    { typed: 'https://parser.example.com/', address: 'https://parser.example.com' },
  ])('is taken from "$typed", and the request says nothing about the user', async ({ typed, address }) => {
    await openConnected(typed);

    expect(request).toHaveBeenCalledExactlyOnceWith(
      `${address}/`,
      expect.objectContaining({ credentials: 'omit', redirect: 'error', referrerPolicy: 'no-referrer' }),
    );
    expect(Object.entries(localStorage)).toStrictEqual([['parser-server', address]]);
  });

  it.each(['ftp://localhost', 'http://', 'not an address', 'http:/localhost:4281', 'http:localhost'])(
    'cannot be "%s"',
    async (typed) => {
      await openPage();
      connect(typed);

      expect(serverStatus()).toContain('This is not an address');
      expect([request.mock.calls.length, localStorage.length]).toStrictEqual([0, 0]);
    },
  );

  it.each([
    {
      name: 'is the render server of the generator',
      reply: () => Response.json({ service: 'generator-render-server' }),
    },
    { name: 'answers with nothing', reply: () => Response.json(null) },
    { name: 'answers with a web page', reply: () => new Response('<h1>Hello</h1>') },
  ])('stays, but gets no PDF, when the server $name', async ({ reply }) => {
    request.mockImplementation(() => Promise.resolve(reply()));
    await openPage();
    connect('localhost:4281');
    await expectText(serverStatus, 'This server cannot be reached.');
    choose(createPdf());

    await expectText(report, 'The server cannot be reached. Nothing was sent.');
    expect(countUploads()).toBe(0);
    expect(localStorage).toHaveLength(1);
  });

  it('can be changed while the old one is still being checked', async () => {
    const late = Promise.withResolvers<Response>();
    request.mockReturnValueOnce(late.promise).mockRejectedValueOnce(new TypeError('Failed to fetch'));
    await openPage();
    connect('localhost:1');
    connect('localhost:2');
    await expectText(serverStatus, 'This server cannot be reached.');

    late.resolve(Response.json(greeting));
    await waitBriefly();
    TestBed.tick();

    expect(serverStatus()).toContain('This server cannot be reached.');
  });

  it('works until the page is closed in a browser that forbids the storage', async () => {
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(forbid);
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(forbid);
    vi.spyOn(Storage.prototype, 'removeItem').mockImplementation(forbid);
    await openConnected();
    removeButton()?.click();
    TestBed.tick();

    expect(serverStatus()).toBe('');
  });
});

describe('a PDF', () => {
  it('is sent without its name', async () => {
    await openConnected();
    const pdf = createPdf();
    choose(pdf);
    await expectText(report, 'Unknown layout');

    expect(request).toHaveBeenLastCalledWith(
      'http://localhost:4281/parse',
      expect.objectContaining({ method: 'POST', body: pdf, headers: { 'Content-Type': 'application/pdf' } }),
    );
  });

  it.each([
    {
      answer: {
        status: 'complete',
        schema_version: { document_type: 'invoice', name: 'wise-web', version: '0001' },
        warnings: [{ code: 'hidden_text' }],
      },
      expected: ['Success, 1 warning', 'Schema: invoice / wise-web, version 0001'],
    },
    {
      answer: {
        status: 'ambiguous',
        schema_version: null,
        warnings: [{ code: 'hidden_text' }],
        matches: [
          { schema_version: { document_type: 'terms', name: 'one', version: '0002' }, warnings: [] },
          {
            schema_version: { document_type: 'terms', name: 'two', version: '0002' },
            warnings: [{ code: 'unknown_label' }],
          },
        ],
      },
      expected: [
        'Ambiguous',
        'Schema: terms / one, version 0002, 1 warning',
        'Schema: terms / two, version 0002, 2 warnings',
      ],
    },
    {
      answer: { status: 'unreadable_file', reason: 'damaged', message: 'The PDF is damaged.', warnings: [] },
      expected: ['Unreadable file', 'The PDF is damaged.'],
    },
  ])('is reported with its schemas or the error: $expected.0', async ({ answer, expected }) => {
    await openConnected();
    serve(() => Response.json(answer));
    choose(createPdf());
    await expectText(report, expected[0]!);

    const lines = Array.from(document.querySelectorAll(':scope .report p'), ({ textContent }) => textContent);
    expect(lines).toStrictEqual(expect.arrayContaining(expected));
  });

  it('gives a file with the exact text of the answer', async () => {
    const files: Blob[] = [];
    const create = vi.spyOn(URL, 'createObjectURL').mockImplementation((file) => {
      files.push(file as Blob);
      return 'blob:made';
    });
    const revoke = vi.spyOn(URL, 'revokeObjectURL').mockReturnValue();
    const names: string[] = [];
    vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (this: HTMLAnchorElement) {
      names.push(this.download);
    });
    const text = '{ "status": "unknown_layout",   "warnings": [], "amount": 1.10 }';
    serve(() => new Response(text));
    await openConnected();
    choose(createPdf('march.PDF'));
    await expectText(report, 'Unknown layout');
    vi.useFakeTimers({ toFake: ['setTimeout'] });
    try {
      document.querySelector<HTMLButtonElement>('.download')?.click();
      vi.runAllTimers();
    } finally {
      vi.useRealTimers();
    }

    expect(create).toHaveBeenCalledOnce();
    expect(names).toStrictEqual(['march.json']);
    await expect(files[0]?.text()).resolves.toBe(text);
    expect(revoke).toHaveBeenCalledExactlyOnceWith('blob:made');
  });

  it.each([
    { reply: () => Response.json({ detail: 'The service is stopping' }, { status: 503 }), reason: 'is stopping.' },
    { reply: () => new Response('Invalid HTTP request received.', { status: 400 }), reason: 'with the error 400.' },
    { reply: () => Response.json({ status: 'from_the_future' }), reason: 'that this page does not understand.' },
    ...[
      null,
      'complete',
      { status: ['unknown_layout'] },
      { status: 'unknown_layout' },
      { status: 'complete', warnings: [] },
      { status: 'complete', warnings: [], schema_version: { document_type: 'invoice', name: 'made' } },
      { status: 'incomplete', warnings: [], schema_version: null },
      { status: 'ambiguous', warnings: [] },
      { status: 'ambiguous', warnings: [], matches: [null] },
      {
        status: 'ambiguous',
        warnings: [],
        matches: [{ schema_version: { document_type: 'invoice', name: 'made', version: '0001' } }],
      },
      { status: 'unreadable_file', warnings: [], reason: 'damaged' },
    ].map((answer) => ({
      reply: () => Response.json(answer),
      reason: 'that this page does not understand.',
    })),
    { reply: () => Response.json({ detail: [{ msg: 'Wrong' }] }, { status: 422 }), reason: 'with the error 422.' },
    { reply: () => Promise.reject(new TypeError('Failed to fetch')), reason: 'broke off. Try again.' },
  ])('that is refused says "$reason", and the server stays connected', async ({ reply, reason }) => {
    await openConnected();
    serve(reply);
    choose(createPdf());

    await expectText(report, reason);
    expect(document.querySelector('.download')).toBeNull();
    expect(serverStatus()).toContain('Connected.');
  });

  it('is not sent when the browser cannot read it, such as a folder', async () => {
    await openConnected();
    const folder = createPdf('folder');
    vi.spyOn(folder, 'slice').mockImplementation(forbid);
    choose(folder);

    await expectText(report, 'The browser cannot read this file. Nothing was sent.');
    expect(countUploads()).toBe(0);
  });

  it('that was chosen last counts, although an earlier one is answered later', async () => {
    const slow = Promise.withResolvers<Response>();
    await openConnected();
    serve(() => slow.promise);
    choose(createPdf('first.pdf'));
    await vi.waitFor(() => {
      expect(countUploads()).toBe(1);
    });
    serve(() => Response.json(unknownLayout));
    choose(createPdf('second.pdf'));
    await expectText(report, 'Unknown layout');

    expect(request.mock.calls[1]![1]!.signal!.aborted).toBe(true);
    slow.resolve(Response.json({ detail: 'Late' }));
    await waitBriefly();
    TestBed.tick();
    expect(report()).toContain('second.pdfUnknown layout');
  });

  it('that was chosen last counts, although the browser can read an earlier one only later', async () => {
    const reading = Promise.withResolvers<ArrayBuffer>();
    const answer = Promise.withResolvers<Response>();
    await openConnected();
    serve(() => answer.promise);
    const slow = createPdf('slow.pdf');
    const start = new Blob();
    vi.spyOn(start, 'arrayBuffer').mockReturnValue(reading.promise);
    vi.spyOn(slow, 'slice').mockReturnValue(start);
    choose(slow);
    const second = createPdf('second.pdf');
    choose(second);
    await vi.waitFor(() => {
      expect(countUploads()).toBe(1);
    });

    reading.resolve(new ArrayBuffer(1));
    await waitBriefly();
    expect(countUploads()).toBe(1);
    expect(request).toHaveBeenLastCalledWith(expect.anything(), expect.objectContaining({ body: second }));
    expect(request.mock.lastCall![1]!.signal!.aborted).toBe(false);
    answer.resolve(Response.json(unknownLayout));
    await expectText(report, 'second.pdfUnknown layout');
  });

  it.each([
    { name: 'removed', change: () => removeButton()?.click() },
    {
      name: 'changed',
      change: () => {
        connect('localhost:4282');
      },
    },
  ])('is given up when the address is $name', async ({ change }) => {
    await openConnected();
    request.mockImplementation((url, options) =>
      (url as string).endsWith('/parse') ? neverAnswer(url, options) : Promise.resolve(Response.json(greeting)),
    );
    choose(createPdf());
    await vi.waitFor(() => {
      expect(countUploads()).toBe(1);
    });
    change();

    await expectText(report, 'The server was changed before it answered.');
  });

  it.each([
    {
      name: 'removed',
      change: () => removeButton()?.click(),
      next: 'Enter the address of your server first. Nothing was sent.',
    },
    {
      name: 'changed',
      change: () => {
        connect('localhost:4282');
      },
      next: 'Reading the PDF',
    },
  ])('waits for a check, and is given up at once when the address is $name', async ({ change, next }) => {
    request.mockImplementation(neverAnswer);
    await openPage();
    connect('localhost:4281');
    choose(createPdf());
    await waitBriefly();
    change();

    await expectText(report, 'The server was changed before it answered.');
    expect(request.mock.calls[0]![1]!.signal!.aborted).toBe(true);
    choose(createPdf('next.pdf'));
    await waitBriefly();
    await expectText(report, next);
    expect(countUploads()).toBe(0);
  });

  it('is given up when the address changes while the page finds out why the upload failed', async () => {
    await openConnected();
    request.mockRejectedValueOnce(new TypeError('Failed to fetch')).mockImplementation(neverAnswer);
    choose(createPdf());
    await expectText(serverStatus, 'Checking whether the server answers');
    connect('localhost:4282');

    await expectText(report, 'The server was changed before it answered.');
    expect(countUploads()).toBe(1);
  });

  it('can be dropped, but not with others', async () => {
    await openConnected();
    expect(drag('drop', [createPdf('one.pdf'), createPdf('two.pdf')]).defaultPrevented).toBe(true);
    expect(report()).toContain('Choose one PDF at a time. Nothing was sent.');
    expect(countUploads()).toBe(0);

    drag('drop', [createPdf('dropped.pdf')]);
    await expectText(report, 'dropped.pdfUnknown layout');
  });

  it('keeps its report when several files are dropped while it is read', async () => {
    const slow = Promise.withResolvers<Response>();
    await openConnected();
    serve(() => slow.promise);
    choose(createPdf());
    await vi.waitFor(() => {
      expect(countUploads()).toBe(1);
    });
    drag('drop', [createPdf('one.pdf'), createPdf('two.pdf')]);
    expect(report()).toContain('march.pdfReading the PDF');
    expect(report()).toContain('The files that you added were not sent.');

    slow.resolve(Response.json(unknownLayout));
    await expectText(report, 'march.pdfUnknown layout');
    drag('drop', [createPdf('one.pdf'), createPdf('two.pdf')]);
    expect(report()).toContain('Choose one PDF at a time. Nothing was sent.');
    expect(report()).not.toContain('The files that you added were not sent.');
  });

  it('waits for the latest check when the user connects again during a check', async () => {
    const latest = Promise.withResolvers<Response>();
    await openPage();
    request.mockImplementationOnce(neverAnswer);
    connect('localhost:4281');
    choose(createPdf());
    await waitBriefly();
    request.mockReturnValueOnce(latest.promise);
    connect('localhost:4281');
    await waitBriefly();
    TestBed.tick();
    expect(report()).toContain('Reading the PDF');

    latest.resolve(Response.json(greeting));
    await expectText(report, 'Unknown layout');
  });

  it('is marked while it is dragged over the page', async () => {
    await openConnected();

    expect(drag('dragover', [createPdf()]).defaultPrevented).toBe(true);
    expect(isMarked()).toBe(true);
    drag('dragleave', [createPdf()]);
    expect(isMarked()).toBe(false);
  });

  it('is not what the user drags when it is text', async () => {
    await openConnected();

    expect([drag('dragover', []), drag('drop', [])].some((event) => event.defaultPrevented)).toBe(false);
    choose();
    expect(report()).toBe('');
  });
});
