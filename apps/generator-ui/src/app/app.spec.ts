import { ChangeDetectionStrategy, Component, type Type } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Title } from '@angular/platform-browser';
import { provideRouter, Router, withComponentInputBinding } from '@angular/router';
import { describe, expect, it, vi } from 'vitest';

import { App } from './app';
import { createRoutes } from './app.routes';
import type { OfferedTemplate, PageLoader } from './offered-template';

@Component({ selector: 'gen-example-page', template: 'Example form', changeDetection: ChangeDetectionStrategy.OnPush })
class ExamplePage {}

const loadPage = vi.fn<PageLoader>(() => Promise.resolve<Type<unknown>>(ExamplePage));
const example: OfferedTemplate = { path: 'invoice/example/0001', label: 'Invoice / Example / 0001', loadPage };

async function openApp(templates: readonly OfferedTemplate[], url = '/'): Promise<HTMLElement> {
  loadPage.mockClear();
  TestBed.configureTestingModule({ providers: [provideRouter(createRoutes(templates), withComponentInputBinding())] });
  const fixture = TestBed.createComponent(App);
  await TestBed.inject(Router).navigateByUrl(url);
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

    const link = app.querySelector(':scope main a');
    expect(link?.textContent.trim()).toBe('Invoice / Example / 0001');
    expect(app.textContent).not.toContain('No templates yet');
    expect(loadPage).not.toHaveBeenCalled();
  });

  it('loads and shows its page when the user chooses it', async () => {
    const app = await openApp([example]);

    app.querySelector<HTMLAnchorElement>(':scope main a')?.click();

    await vi.waitFor(() => {
      expect(app.querySelector('main')?.textContent).toContain('Example form');
    });
    expect(loadPage).toHaveBeenCalledOnce();
    expect(TestBed.inject(Title).getTitle()).toBe('Invoice / Example / 0001 - Invoice generator');
  });

  it('returns to the list from an unknown address', async () => {
    const app = await openApp([example], '/invoice/unknown/0001');

    expect(app.querySelector('h1')?.textContent).toBe('Choose a template');
  });
});
