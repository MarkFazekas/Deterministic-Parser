import { signal, type WritableSignal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import type { FieldPath, Template, TemplatePage } from '@generator/shared';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import * as z from 'zod';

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

beforeEach(() => {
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
    expect(button().textContent).toBe(label);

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
