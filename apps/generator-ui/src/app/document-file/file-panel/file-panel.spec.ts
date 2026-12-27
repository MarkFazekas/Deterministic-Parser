import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import type { FieldPath, Template, TemplatePage } from '@generator/shared';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import * as z from 'zod';

import { offeredTemplates, type TemplateForm } from '../../offered-template';
import { FilePanel } from './file-panel';

const template: Template<{ readonly text: string }> = {
  id: { documentType: 'invoice', name: 'example', version: '0001' },
  inputSchema: z.strictObject({ text: z.string().refine((text) => text !== 'refused', { error: 'Must be good' }) }),
  body: '',
  styles: '',
  fonts: [],
  present: ({ text }) => ({ title: `Example: ${text.slice(0, 9)}`, values: {} }),
};
const form: TemplateForm = { page: vi.fn<() => never>(), template: template, labels: { text: 'Text' } };

const text = signal('');
const errors = signal<readonly FieldPath[]>([]);
const page: TemplatePage = {
  listErrors: errors,
  focusFirstError: vi.fn<() => void>(),
  toDocument: () => ({ text: text() }),
  loadDocument: vi.fn<(document: unknown) => void>(),
};
const saved = vi.fn<(text: string) => void>();
const downloads: string[] = [];

beforeEach(async () => {
  text.set('hello');
  errors.set([]);
  saved.mockReset();
  downloads.length = 0;
  URL.createObjectURL = vi.fn<() => string>(() => 'blob:file');
  URL.revokeObjectURL = vi.fn<() => void>();
  vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (this: HTMLAnchorElement) {
    downloads.push(`${this.href} ${this.download}`);
  });
  TestBed.configureTestingModule({ providers: [provideRouter([]), { provide: offeredTemplates, useValue: [] }] });
  const fixture = TestBed.createComponent(FilePanel);
  fixture.componentRef.setInput('form', form);
  fixture.componentRef.setInput('page', page);
  fixture.componentInstance.saved.subscribe(saved);
  document.body.replaceChildren(fixture.nativeElement as HTMLElement);
  await fixture.whenStable();
});

afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
});

function click(name: string): void {
  const buttons = [...document.querySelectorAll('button')];
  buttons.find(({ textContent }) => textContent.trim() === name)?.click();
  TestBed.tick();
}

function refusal(): string | undefined {
  return document.querySelector('[role="alert"]')?.textContent.trim();
}

it('downloads the document under a name made of its title, and forgets the copy later', () => {
  vi.useFakeTimers({ toFake: ['setTimeout'] });
  click('Save to a file');

  expect(downloads).toStrictEqual(['blob:file Example- hello.json']);
  expect(saved).toHaveBeenCalledExactlyOnceWith('{\n  "text": "hello"\n}\n');
  expect(document.querySelector('[role="status"]')?.textContent).toContain('“Example- hello.json”');
  vi.runAllTimers();
  expect(URL.revokeObjectURL).toHaveBeenCalledExactlyOnceWith('blob:file');
});

it('says that it is saved until something changes', () => {
  click('Save to a file');
  text.set('changed');
  TestBed.tick();

  expect(document.querySelector('[role="status"]')?.textContent).toBe('');
});

it('names the wrong fields, leads to the first, and saves nothing', () => {
  errors.set([['text']]);
  click('Save to a file');

  expect(refusal()).toBe('Not saved. Correct these first:Text');
  click('Go to the first');
  expect(page.focusFirstError).toHaveBeenCalledOnce();
  expect([downloads.length, saved.mock.calls.length]).toStrictEqual([0, 0]);

  errors.set([]);
  TestBed.tick();
  expect(refusal()).toBeUndefined();
});

it('says why the template refused what the page accepted', () => {
  text.set('refused');
  click('Save to a file');

  expect(refusal()).toBe('Not saved. Correct these first:Text: Must be good');
  expect(downloads).toStrictEqual([]);
});

it('does not save what could not be loaded again', () => {
  text.set('x'.repeat(10_000_000));
  click('Save to a file');

  expect(refusal()).toBe('Not saved. The document is too long to be loaded again.');
  expect(downloads).toStrictEqual([]);
});
