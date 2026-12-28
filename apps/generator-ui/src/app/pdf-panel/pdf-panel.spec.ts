import { signal, type WritableSignal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import type { FieldPath, Template, TemplatePage } from '@generator/shared';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import * as z from 'zod';

import type { PdfOutcome, ServerStatus } from '../render-server/render-server';
import { RenderServer } from '../render-server/render-server';
import { PdfPanel } from './pdf-panel';

const template: Template<{ readonly text: string }> = {
  id: { documentType: 'invoice', name: 'example', version: '0001' },
  inputSchema: z.strictObject({ text: z.string().max(10, { error: 'Must be short' }) }),
  body: '<p>{{ text }}</p>',
  styles: '',
  fonts: [],
  present: ({ text }) => ({ title: `Example: ${text}`, values: { text } }),
};

/** The dialog of the browser, which the test environment does not have. */
const openDialog = vi.fn<(printed: Window) => void>();
const loadFont = vi.fn<() => Promise<void>>();

const status = signal<ServerStatus>('none');
const makePdf = vi.fn<(text: string) => Promise<PdfOutcome>>();
const check = vi.fn<() => Promise<void>>();

beforeEach(() => {
  status.set('none');
  makePdf.mockReset();
  check.mockReset().mockResolvedValue();
  TestBed.configureTestingModule({
    providers: [
      { provide: RenderServer, useValue: { status, address: signal('http://localhost:4280'), makePdf, check } },
    ],
  });
  vi.spyOn(HTMLIFrameElement.prototype, 'contentWindow', 'get').mockImplementation(function (this: HTMLIFrameElement) {
    const printed = this.contentDocument!.defaultView!;
    // The test environment knows neither `srcdoc` nor fonts.
    if (printed.document.title === '') {
      const filled = new DOMParser().parseFromString(this.srcdoc, 'text/html');
      printed.document.documentElement.replaceWith(filled.documentElement);
    }
    Object.assign(this.contentDocument!, { fonts: [{ load: loadFont }] });
    printed.print = () => {
      openDialog(printed);
    };
    return printed;
  });
  openDialog.mockReset();
  loadFont.mockReset().mockResolvedValue();
  document.title = 'Page';
});

afterEach(() => {
  vi.restoreAllMocks();
});

interface TestPage extends TemplatePage {
  readonly errors: WritableSignal<number>;
}

/** Shows the panel for a page with the given text. */
async function openPanel(text = 'hello'): Promise<TestPage> {
  const errors = signal(0);
  const page = {
    errors,
    listErrors: () => Array.from({ length: errors() }, (): FieldPath => ['text']),
    focusFirstError: vi.fn<() => void>(),
    toDocument: () => ({ text }),
    loadDocument: vi.fn<(document: unknown) => void>(),
  };
  const fixture = TestBed.createComponent(PdfPanel);
  fixture.componentRef.setInput('page', page);
  fixture.componentRef.setInput('template', template);
  document.body.replaceChildren(fixture.nativeElement as HTMLElement);
  await fixture.whenStable();
  return page;
}

function button(): HTMLButtonElement {
  return document.querySelector('button')!;
}

function countFrames(): number {
  return document.querySelectorAll('iframe').length;
}

async function openPrintDialog(): Promise<Window> {
  button().click();
  await vi.waitFor(() => {
    expect(openDialog).toHaveBeenCalledOnce();
  });
  return openDialog.mock.lastCall![0];
}

async function waitForCleanPage(): Promise<void> {
  await vi.waitFor(() => {
    expect(countFrames()).toBe(0);
  });
}

describe('printing', () => {
  it('prints the filled document under a file name made of its title', async () => {
    await openPanel();
    const { document: printed } = await openPrintDialog();

    expect(printed.querySelector('p')?.textContent).toBe('hello');
    expect([printed.title, document.title]).toStrictEqual(['Example- hello', 'Example- hello']);
    expect(document.querySelector('iframe')?.getAttribute('sandbox')).toBe('allow-same-origin allow-modals');
  });

  it('waits for the fonts, and does without one that fails', async () => {
    await openPanel();
    const font = Promise.withResolvers<undefined>();
    loadFont.mockReturnValue(font.promise);
    button().click();
    await vi.waitFor(() => {
      expect(loadFont).toHaveBeenCalledOnce();
    });
    expect(openDialog).not.toHaveBeenCalled();

    font.reject(new Error('broken'));
    await vi.waitFor(() => {
      expect(openDialog).toHaveBeenCalledOnce();
    });
  });

  it.each([
    { sign: 'the frame reports it', send: (printed: Window) => printed.dispatchEvent(new Event('afterprint')) },
    { sign: 'the page reports it', send: () => dispatchEvent(new Event('afterprint')) },
    { sign: 'the user clicks again', send: () => document.body.dispatchEvent(new Event('click')) },
    { sign: 'the user types again', send: () => document.body.dispatchEvent(new Event('keydown')) },
  ])('cleans up after the dialog is closed, when $sign', async ({ send }) => {
    await openPanel();
    const printed = await openPrintDialog();
    expect(countFrames()).toBe(1);

    send(printed);
    await waitForCleanPage();

    expect(document.title).toBe('Page');
  });

  it('opens one dialog for a double click, and another one later', async () => {
    await openPanel();
    button().click();
    await openPrintDialog();
    expect(countFrames()).toBe(1);
    document.body.click();
    await waitForCleanPage();

    openDialog.mockClear();
    await openPrintDialog();

    expect(countFrames()).toBe(1);
  });

  it('restores the title of the page after a name with several spaces', async () => {
    await openPanel('a   b');
    await openPrintDialog();
    expect(document.title).toBe('Example- a b');
    document.body.click();
    await waitForCleanPage();

    expect(document.title).toBe('Page');
  });

  it('keeps the title of a page opened in the meantime', async () => {
    await openPanel();
    await openPrintDialog();
    document.title = 'Other page';
    document.body.click();
    await waitForCleanPage();

    expect(document.title).toBe('Other page');
  });
});

describe('without a document', () => {
  it.each([
    { count: 1, label: 'Correct 1 value to print' },
    { count: 2, label: 'Correct 2 values to print' },
  ])('says "$label" and leads to the first', async ({ count, label }) => {
    const page = await openPanel();
    page.errors.set(count);
    TestBed.tick();
    expect(button().textContent.trim()).toBe(label);

    button().click();

    expect(page.focusFirstError).toHaveBeenCalledOnce();
    expect(countFrames()).toBe(0);
  });

  it('says why the template refused what the page accepted', async () => {
    await openPanel('much too long');
    button().click();
    TestBed.tick();

    expect(document.querySelector('[role="alert"]')?.textContent).toBe('Must be short');
    expect(countFrames()).toBe(0);
  });
});

function labels(): (string | undefined)[] {
  return Array.from(document.querySelectorAll('button'), ({ textContent }) => textContent.trim());
}

function problem(): string | undefined {
  return document.querySelector('[role="alert"]')?.textContent;
}

describe('with a render server', () => {
  const downloads: string[] = [];

  beforeEach(() => {
    downloads.length = 0;
    URL.createObjectURL = vi.fn<() => string>(() => 'blob:pdf');
    vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (this: HTMLAnchorElement) {
      downloads.push(`${this.href} ${this.download}`);
    });
    status.set('available');
  });

  it('offers one click only while it answers, and looks for it when the form opens', async () => {
    await openPanel();
    expect(labels()).toStrictEqual(['Download the PDF', 'Print or save as PDF']);
    expect(check).toHaveBeenCalledOnce();

    status.set('checking');
    TestBed.tick();
    expect(labels()).toStrictEqual(['Print or save as PDF']);

    status.set('unreachable');
    TestBed.tick();
    expect(labels()).toStrictEqual(['Print or save as PDF', 'Check the server again']);
    expect(document.body.textContent).toContain('http://localhost:4280 cannot be reached. Printing still works.');
  });

  it('sends the document once and downloads its PDF under a name made of its title', async () => {
    await openPanel();
    const made = Promise.withResolvers<PdfOutcome>();
    makePdf.mockReturnValue(made.promise);
    button().click();
    button().click();
    TestBed.tick();
    expect(document.querySelector('[role="status"]')?.textContent).toBe('Making the PDF…');

    made.resolve({ ok: true, pdf: new Blob() });
    await vi.waitFor(() => {
      expect(downloads).toStrictEqual(['blob:pdf Example- hello.pdf']);
    });
    expect(makePdf.mock.calls).toStrictEqual([['{"text":"hello"}']]);
    TestBed.tick();
    expect(document.querySelector('[role="status"]')?.textContent).toContain('“Example- hello.pdf”');
  });

  it('says why there is no PDF', async () => {
    await openPanel();
    makePdf.mockResolvedValue({ ok: false, reason: 'The render server did not answer.' });
    button().click();

    await vi.waitFor(() => {
      TestBed.tick();
      expect(problem()).toBe('No PDF was made. The render server did not answer. Your form is unchanged.');
    });
    expect(downloads).toStrictEqual([]);
  });

  it('leads to the first wrong value and sends nothing', async () => {
    const page = await openPanel();
    page.errors.set(2);
    TestBed.tick();
    expect(labels()).toStrictEqual(['Correct 2 values to download', 'Correct 2 values to print']);
    button().click();

    expect(page.focusFirstError).toHaveBeenCalledOnce();
    expect(makePdf).not.toHaveBeenCalled();
  });

  it('does not send what the template refuses', async () => {
    await openPanel('much too long');
    button().click();
    TestBed.tick();

    expect(problem()).toBe('Must be short');
    expect(makePdf).not.toHaveBeenCalled();
  });

  it('does not send what the server would refuse as too long', async () => {
    const page = await openPanel();
    vi.spyOn(page, 'toDocument').mockReturnValue({ text: 'hello', toJSON: () => 'x'.repeat(10_000_000) });
    vi.spyOn(template.inputSchema, 'safeParse').mockReturnValue({ success: true, data: { text: 'hello' } });
    button().click();
    TestBed.tick();

    expect(problem()).toBe('The document is too long.');
    expect(makePdf).not.toHaveBeenCalled();
  });
});
