import type { Type } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Title } from '@angular/platform-browser';
import { provideRouter, Router, withComponentInputBinding } from '@angular/router';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { ExamplePage } from '../example/example-page';
import { templatePages } from '../example/template-pages';
import { App } from './app';
import { createRoutes } from './app.routes';
import { type OfferedTemplate, offerTemplates, type PageLoader } from './offered-template';

const loadPage = vi.fn<PageLoader>();
const example: OfferedTemplate = { path: 'invoice/example/0001', label: 'Invoice / Example / 0001', loadPage };

beforeEach(() => {
  loadPage.mockReset().mockResolvedValue(ExamplePage satisfies Type<unknown>);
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

describe('with a template', () => {
  it('lists it without loading its page', async () => {
    const app = await openApp([example]);

    expect(app.querySelector(':scope main a')?.textContent.trim()).toBe('Invoice / Example / 0001');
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
    expect(TestBed.inject(Title).getTitle()).toBe('Invoice / Example / 0001 - Invoice generator');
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

it('offers the registered template of the example build', async () => {
  const { listTemplates } = await import('@generator/core');
  const [template] = offerTemplates(listTemplates(), templatePages);

  expect(template?.label).toBe('Invoice / Wise Web / 0001');
  expect(await template?.loadPage()).toBe(ExamplePage);
});
