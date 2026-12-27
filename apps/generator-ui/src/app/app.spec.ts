import { ChangeDetectionStrategy, Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Title } from '@angular/platform-browser';
import { provideRouter, Router, withComponentInputBinding } from '@angular/router';
import type { Template, TemplatePage } from '@generator/shared';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import * as z from 'zod';

import { App } from './app';
import { createRoutes } from './app.routes';
import { type OfferedTemplate, offerTemplates, type PageLoader } from './offered-template';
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
  readonly template = exampleTemplate;
  readonly countErrors = (): number => 0;
  readonly focusFirstError = vi.fn<() => void>();
  readonly toDocument = vi.fn<() => unknown>();
}

const loadPage = vi.fn<PageLoader>();
const [example] = offerTemplates({ 'invoice/example/0001': loadPage }) as [OfferedTemplate];

beforeEach(() => {
  loadPage.mockReset().mockResolvedValue(ExamplePage);
});

async function openApp(templates: readonly OfferedTemplate[], url = '/'): Promise<HTMLElement> {
  TestBed.configureTestingModule({ providers: [provideRouter(createRoutes(templates), withComponentInputBinding())] });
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
    expect(app.querySelector('footer')?.textContent.trim()).toBe('Not certified invoicing software.');
  });
});

describe('with several document types', () => {
  const templates = offerTemplates({
    'invoice/example/0001': loadPage,
    'terms-of-service/example/0001': loadPage,
    'invoice/example/0002': loadPage,
  });

  it('groups the templates by document type', async () => {
    const app = await openApp(templates);
    const entries = Array.from(app.querySelectorAll(':scope main h2, :scope main a'), (entry) => [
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
    expect(loadPage).not.toHaveBeenCalled();
  });

  it('loads its page when the user chooses it, and moves the focus to the heading', async () => {
    const app = await openApp([example]);

    app.querySelector<HTMLAnchorElement>(':scope main a')?.click();

    await vi.waitFor(() => {
      expect(document.activeElement?.textContent).toBe('Example form');
    });
    expect(loadPage).toHaveBeenCalledOnce();
    expect(app.querySelector(':scope gen-pdf-panel button')?.textContent).toBe('Print or save as PDF');
    expect(TestBed.inject(Title).getTitle()).toBe('Invoice / Example / 0001 - Document Generator');
  });

  it('returns to the list from an unknown address', async () => {
    const app = await openApp([example], '/invoice/unknown/0001');

    expect(app.querySelector('h1')?.textContent).toBe('Choose a template');
  });

  it('says that its page could not be loaded until the next page opens', async () => {
    loadPage.mockRejectedValue(new Error('missing file'));
    const app = await openApp([example], '/invoice/example/0001');

    expect(app.querySelector('[role="alert"]')?.textContent).toContain('This page could not be loaded');

    await TestBed.inject(Router).navigateByUrl('/');
    await vi.waitFor(() => {
      expect(app.querySelector('[role="alert"]')).toBeNull();
    });
  });
});

it.each(Object.entries(templatePages))('loads the page of %s, with a heading', async (path, loadRealPage) => {
  const app = await openApp(offerTemplates({ [path]: loadRealPage }), `/${path}`);

  expect(app.querySelectorAll('h1')).toHaveLength(1);
});
