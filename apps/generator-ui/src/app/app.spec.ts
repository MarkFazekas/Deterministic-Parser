import { ChangeDetectionStrategy, Component, type DebugElement, getDebugNode, signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Title } from '@angular/platform-browser';
import { provideRouter, Router, RouteReuseStrategy, withComponentInputBinding } from '@angular/router';
import type { FieldPath, Template, TemplatePage } from '@generator/shared';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import * as z from 'zod';

import { App } from './app';
import { createRoutes } from './app.routes';
import { NewPageStrategy } from './new-page-strategy';
import { type FormLoader, type OfferedTemplate, offeredTemplates, offerTemplates } from './offered-template';
import { templatePages } from './template-pages';

const exampleTemplate: Template = {
  id: { documentType: 'invoice', name: 'example', version: '0001' },
  inputSchema: z.unknown(),
  body: '',
  styles: '',
  fonts: [],
  present: () => ({ title: 'Example', values: {} }),
};

@Component({
  selector: 'gen-example-page',
  template: '<h1>Example form</h1>',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
class ExamplePage implements TemplatePage {
  readonly errors = signal<readonly FieldPath[]>([]);
  /** A template can require a field that a new form leaves empty. */
  readonly listErrors = (): readonly FieldPath[] => [
    ...(this.text() === 'incomplete' ? [['amount']] : []),
    ...this.errors(),
  ];
  readonly focusFirstError = vi.fn<() => void>();
  readonly text = signal('');
  readonly toDocument = (): unknown => ({ template: 'invoice/example/0001', text: this.text() });
  loadDocument(document: unknown): void {
    this.text.set((document as { readonly text: string }).text);
  }
}

const loadForm = vi.fn<FormLoader>();
const [example] = offerTemplates({ 'invoice/example/0001': loadForm }) as [OfferedTemplate];

beforeEach(() => {
  loadForm.mockReset().mockResolvedValue({ page: ExamplePage, template: exampleTemplate, labels: {} });
});

async function openApp(templates: readonly OfferedTemplate[], url = '/'): Promise<HTMLElement> {
  TestBed.configureTestingModule({
    providers: [
      { provide: offeredTemplates, useValue: templates },
      { provide: RouteReuseStrategy, useExisting: NewPageStrategy },
      provideRouter(createRoutes(templates), withComponentInputBinding()),
    ],
  });
  const fixture = TestBed.createComponent(App);
  document.body.append(fixture.nativeElement as HTMLElement);
  await Promise.allSettled([TestBed.inject(Router).navigateByUrl(url)]);
  await fixture.whenStable();
  return fixture.nativeElement as HTMLElement;
}

describe('without templates', () => {
  it('says so and shows the disclaimer', async () => {
    const app = await openApp([]);

    expect(app.querySelector('main')?.textContent).toContain('No templates yet');
    const lines = Array.from(app.querySelectorAll(':scope footer p'), (line) => line.textContent.trim());
    expect(lines).toStrictEqual(['Not certified invoicing software.', 'Open-source licences']);
  });
});

describe('with several document types', () => {
  const templates = offerTemplates({
    'invoice/example/0001': loadForm,
    'terms-of-service/example/0001': loadForm,
    'invoice/example/0002': loadForm,
  });

  it('groups the templates by document type', async () => {
    const app = await openApp(templates);
    const entries = Array.from(app.querySelectorAll(':scope mat-nav-list h2, :scope mat-nav-list a'), (entry) => [
      entry.tagName,
      entry.textContent.trim(),
    ]);

    expect(entries).toStrictEqual([
      ['H2', 'Invoice'],
      ['A', 'Example / 0001'],
      ['A', 'Example / 0002'],
      ['H2', 'Terms Of Service'],
      ['A', 'Example / 0001'],
    ]);
  });

  it('opens a template that is not an invoice', async () => {
    const app = await openApp(templates, '/terms-of-service/example/0001');

    expect(app.querySelector('h1')?.textContent).toBe('Example form');
    expect(TestBed.inject(Title).getTitle()).toBe('Terms Of Service / Example / 0001 - Document Generator');
  });
});

describe('with a template', () => {
  it('lists it without loading its page', async () => {
    const app = await openApp([example]);

    expect(app.querySelector(':scope main a')?.textContent.trim()).toBe('Example / 0001');
    expect(app.textContent).not.toContain('No templates yet');
    expect(loadForm).not.toHaveBeenCalled();
  });

  it('loads its page when the user chooses it, and moves the focus to the heading', async () => {
    const app = await openApp([example]);

    app.querySelector<HTMLAnchorElement>(':scope main a')?.click();

    await vi.waitFor(() => {
      expect(document.activeElement?.textContent).toBe('Example form');
    });
    expect(app.querySelector(':scope gen-pdf-panel button')?.textContent.trim()).toBe('Print or save as PDF');
    expect(TestBed.inject(Title).getTitle()).toBe('Invoice / Example / 0001 - Document Generator');
  });

  it('returns to the list from an unknown address', async () => {
    const app = await openApp([example], '/invoice/unknown/0001');

    expect(app.querySelector('h1')?.textContent).toBe('Choose a template');
  });

  it('says that its page could not be loaded until the next page opens', async () => {
    loadForm.mockRejectedValue(new Error('missing file'));
    const app = await openApp([example], '/invoice/example/0001');

    expect(app.querySelector('[role="alert"]')?.textContent).toContain('This page could not be loaded');

    await TestBed.inject(Router).navigateByUrl('/');
    await vi.waitFor(() => {
      expect(app.querySelector('gen-load-error')).toBeNull();
    });
  });
});

/** The open page of the example. */
function page(app: HTMLElement): ExamplePage {
  return (getDebugNode(app.querySelector('gen-example-page')) as DebugElement).componentInstance as ExamplePage;
}

function leave(): boolean {
  return dispatchEvent(new Event('beforeunload', { cancelable: true }));
}

async function answer(name: string): Promise<void> {
  await vi.waitFor(() => {
    const buttons = [...document.querySelectorAll<HTMLElement>('gen-leave-dialog button')];
    expect(buttons).toHaveLength(2);
    buttons.find(({ textContent }) => textContent.trim() === name)?.click();
  });
}

function createFile(document: object): File {
  return new File([JSON.stringify(document)], 'march.json');
}

function chooseFile(app: HTMLElement, file: File): void {
  const picker = app.querySelector<HTMLInputElement>(':scope gen-load-button input')!;
  Object.defineProperty(picker, 'files', { value: [file], configurable: true });
  picker.dispatchEvent(new Event('change'));
}

async function load(app: HTMLElement, document: object): Promise<void> {
  chooseFile(app, createFile(document));
  await vi.waitFor(() => {
    expect(app.querySelector('gen-example-page')).not.toBeNull();
  });
}

it('keeps the file that was chosen last, although an earlier one from another page is read later', async () => {
  const app = await openApp([example]);
  const slowFile = createFile({ template: 'invoice/example/0001', text: 'first' });
  const bytes = await slowFile.arrayBuffer();
  const reading = Promise.withResolvers<ArrayBuffer>();
  vi.spyOn(slowFile, 'arrayBuffer').mockReturnValue(reading.promise);
  chooseFile(app, slowFile);
  await TestBed.inject(Router).navigateByUrl('/invoice/example/0001');
  await vi.waitFor(() => {
    expect(app.querySelector('gen-file-panel')).not.toBeNull();
  });
  chooseFile(app, createFile({ template: 'invoice/example/0001', text: 'second' }));
  await vi.waitFor(() => {
    expect(page(app).text()).toBe('second');
  });

  const navigate = vi.spyOn(TestBed.inject(Router), 'navigateByUrl');
  reading.resolve(bytes);
  // Longer than reading takes.
  await new Promise((resolve) => {
    setTimeout(resolve, 100);
  });

  expect(navigate).not.toHaveBeenCalled();
  expect(page(app).text()).toBe('second');
});

describe('unsaved changes', () => {
  const other = offerTemplates({ 'invoice/other/0001': loadForm });

  it('do not exist in a new or loaded form', async () => {
    const app = await openApp([example, ...other]);
    await load(app, { template: 'invoice/other/0001', text: 'loaded' });

    expect(page(app).text()).toBe('loaded');
    expect(leave()).toBe(true);
    await expect(TestBed.inject(Router).navigateByUrl('/')).resolves.toBe(true);
  });

  it('do not come from a required field that has been empty from the start', async () => {
    const app = await openApp([example]);
    await load(app, { template: 'invoice/example/0001', text: 'incomplete' });
    expect(leave()).toBe(true);

    page(app).errors.set([['issueDate']]);
    expect(leave()).toBe(false);
  });

  it('are kept or given up as the user answers, also when a file is loaded', async () => {
    const app = await openApp([example, ...other], '/invoice/example/0001');
    page(app).text.set('typed');
    expect(leave()).toBe(false);

    await load(app, { template: 'invoice/other/0001', text: 'loaded' });
    await answer('Keep editing');
    await vi.waitFor(() => {
      expect(document.querySelector('gen-leave-dialog')).toBeNull();
    });
    expect(page(app).text()).toBe('typed');

    await load(app, { template: 'invoice/example/0001', text: 'loaded' });
    await answer('Discard changes');
    await vi.waitFor(() => {
      expect(page(app).text()).toBe('loaded');
    });
    expect(leave()).toBe(true);
  });

  it('are asked about once, although the user leaves twice', async () => {
    const app = await openApp([example], '/invoice/example/0001');
    page(app).text.set('typed');
    const router = TestBed.inject(Router);
    const attempts = [router.navigateByUrl('/'), router.navigateByUrl('/unknown')];
    await answer('Discard changes');

    await expect(Promise.all(attempts)).resolves.toStrictEqual([false, true]);
    expect(app.querySelector('h1')?.textContent).toBe('Choose a template');
  });
});

it.each(Object.entries(templatePages))('loads the page of %s, with a heading', async (path, loadRealForm) => {
  const app = await openApp(offerTemplates({ [path]: loadRealForm }), `/${path}`);

  expect(app.querySelectorAll('h1')).toHaveLength(1);
});
