import { Location } from '@angular/common';
import { DOCUMENT } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { expect, it, vi } from 'vitest';

import { LoadError } from './load-error';

it('reloads the failed page on request', () => {
  const reload = vi.fn<() => void>();
  // Only for the component, because Angular itself needs the real document.
  TestBed.overrideComponent(LoadError, {
    add: { providers: [{ provide: DOCUMENT, useValue: { location: { reload } } }] },
  });
  const fixture = TestBed.createComponent(LoadError);

  fixture.componentRef.setInput('url', '/invoice/example/0001');
  (fixture.nativeElement as HTMLElement).querySelector('button')?.click();

  expect(TestBed.inject(Location).path()).toBe('/invoice/example/0001');
  expect(reload).toHaveBeenCalledOnce();
});
