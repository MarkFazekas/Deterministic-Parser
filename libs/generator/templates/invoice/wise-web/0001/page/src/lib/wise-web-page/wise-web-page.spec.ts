import { ApplicationRef, type DebugElement, getDebugNode } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { WiseWebPage } from './wise-web-page';

// The smallest PNG file: one transparent pixel.
const pixel = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==';

const page = document.createElement('main');

beforeEach(async () => {
  document.body.replaceChildren(page);
  page.replaceChildren(TestBed.createComponent(WiseWebPage).nativeElement as HTMLElement);
  await settle();
});

function settle(): Promise<void> {
  return TestBed.inject(ApplicationRef).whenStable();
}

function component(): WiseWebPage {
  return (getDebugNode(page.firstElementChild) as DebugElement).componentInstance as WiseWebPage;
}

function rows(): HTMLElement[] {
  return [...page.querySelectorAll<HTMLElement>('[role="group"][aria-label^="Item"]')];
}

/** Finds a field by its label, in the page or in one item. */
function field(label: string, parent = page): HTMLInputElement {
  const labels = [...parent.querySelectorAll('label')];
  const id = labels.find(({ textContent }) => textContent.trim() === label)?.htmlFor;
  return parent.querySelector<HTMLInputElement>(`#${CSS.escape(id ?? '')}`)!;
}

function button(name: string): HTMLButtonElement {
  const buttons = [...document.querySelectorAll('button')];
  return buttons.find((element) => (element.ariaLabel ?? element.textContent).trim() === name)!;
}

async function type(target: HTMLInputElement, value: string): Promise<void> {
  target.focus();
  target.value = value;
  target.dispatchEvent(new Event('input'));
  target.blur();
  await settle();
}

async function click(name: string): Promise<void> {
  button(name).click();
  await settle();
}

function logoState(): string {
  return `${page.querySelector('[role="alert"]')?.textContent ?? ''} ${page.querySelector('img')?.src ?? ''}`;
}

async function pickLogo(name: string, bytes: Uint8Array<ArrayBuffer>): Promise<void> {
  const picker = page.querySelector<HTMLInputElement>('input[type="file"]')!;
  const files = [new File([bytes], name)];
  Object.defineProperty(picker, 'files', { value: files, configurable: true });
  const before = logoState();
  picker.dispatchEvent(new Event('change'));
  await vi.waitFor(() => {
    expect(logoState()).not.toBe(before);
  });
  await settle();
}

function descriptions(): string[] {
  return rows().map((row) => field('Description', row).value);
}

describe('amounts', () => {
  it('follow the items although another field is wrong', async () => {
    await type(field('Shipping'), '-1');
    await type(field('Unit cost', rows()[0]), '12,5');
    await type(field('Quantity', rows()[0]), '40');

    expect(rows()[0]?.textContent).toContain('500');
    expect(page.querySelector('dl')?.textContent).toContain('US$ 500');
    expect(page.textContent).toContain('Not final');
  });

  it('show an error at the right row, although an unused row before it is not part of the document', async () => {
    await click('Add item');
    await type(field('Unit cost', rows()[1]), 'ten');

    expect(rows()[1]?.querySelector('mat-error')?.textContent).toContain('Must be a number');
    expect(rows()[1]?.querySelector('.amount-value')?.textContent).toBe('–');
    expect(rows()[0]?.querySelector('mat-error')).toBeNull();
  });
});

it('calls the totals final although a text is wrong', async () => {
  await type(field('Description', rows()[0]), String.fromCodePoint(1));

  expect(page.textContent).toContain('1 value needs correction.');
  expect(page.textContent).not.toContain('Not final');
});

describe('items', () => {
  beforeEach(async () => {
    await type(field('Description', rows()[0]), 'first');
    await click('Add item');
    await type(field('Description', rows()[1]), 'second');
  });

  it('change places when one is dropped elsewhere', async () => {
    const list = getDebugNode(page.querySelector('ol')) as DebugElement;
    const focus = vi.fn<() => void>();
    const item = { data: { focus } };

    list.triggerEventHandler('cdkDropListDropped', { previousIndex: 1, currentIndex: 1, item });
    expect(descriptions()).toStrictEqual(['first', 'second']);

    list.triggerEventHandler('cdkDropListDropped', { previousIndex: 1, currentIndex: 0, item });
    await settle();
    expect(descriptions()).toStrictEqual(['second', 'first']);
    expect(focus).toHaveBeenCalledOnce();
  });

  it('change places from the menu', async () => {
    await click('Move item 1');
    expect(button('Move up').disabled).toBe(true);
    await click('Move down');

    expect(descriptions()).toStrictEqual(['second', 'first']);
    expect(document.activeElement?.ariaLabel).toBe('Move item 2');
  });

  it('move the focus to the next item on Enter, which adds one after the last', async () => {
    for (const row of rows()) {
      field('Quantity', row).dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
      await settle();
    }

    expect(descriptions()).toStrictEqual(['first', 'second', '']);
    expect(document.activeElement).toBe(field('Description', rows()[2]));
  });

  it.each([1, 2])('come back to their place after removing item %i', async (position) => {
    await click(`Remove item ${String(position)}`);
    await click(`Undo removing item ${String(position)}`);

    expect(descriptions()).toStrictEqual(['first', 'second']);
    expect(document.activeElement).toBe(field('Description', rows()[position - 1]));
  });

  it('leave one empty row when the last is removed', async () => {
    await click('Remove item 1');
    expect(descriptions()).toStrictEqual(['second']);

    await click('Remove item 1');
    expect(descriptions()).toStrictEqual(['']);
    expect(document.activeElement).toBe(field('Description', rows()[0]));

    await click('Undo removing item 1');
    expect(descriptions()).toStrictEqual(['second']);
  });
});

describe('logo', () => {
  const image = Uint8Array.from(atob(pixel), (character) => character.codePointAt(0) ?? 0);

  it('takes its type from the file and not from its name, and can be removed', async () => {
    await pickLogo('logo.jpg', image);
    expect(page.querySelector('img')?.src).toBe(`data:image/png;base64,${pixel}`);

    await click('Remove logo');
    expect(page.querySelector('img')).toBeNull();
    expect(document.activeElement).toBe(button('Choose logo'));
  });

  it('stays when a new file cannot be used', async () => {
    await pickLogo('logo.png', image);
    await pickLogo('broken.png', image.slice(0, 40));

    expect(page.querySelector('[role="alert"]')?.textContent).toMatch(/^broken\.png: Must be a real PNG file/);
    expect(page.querySelector('img')).not.toBeNull();
  });

  it('must be a PNG or JPEG image', async () => {
    await pickLogo('logo.svg', new TextEncoder().encode('<svg/>'));

    expect(page.querySelector('[role="alert"]')?.textContent).toBe('logo.svg: Must be a PNG or JPEG image');
  });

  it('says when the file cannot be read', async () => {
    vi.spyOn(Blob.prototype, 'arrayBuffer').mockRejectedValueOnce(new Error('deleted'));
    await pickLogo('logo.png', image);

    expect(page.querySelector('[role="alert"]')?.textContent).toBe('logo.png: Could not be read');
  });

  it('stays without a file when the user cancels', () => {
    page.querySelector('input[type="file"]')?.dispatchEvent(new Event('change'));

    expect(page.querySelector('img')).toBeNull();
  });
});

describe('currency', () => {
  it.each([
    { typed: 'eur', kept: 'EUR - Euro' },
    { typed: 'forint', kept: 'HUF - Hungarian Forint' },
    { typed: 'dollar', kept: 'USD - US Dollar' },
    { typed: '', kept: 'USD - US Dollar' },
  ])('becomes $kept after typing "$typed" and leaving', async ({ typed, kept }) => {
    await type(field('Currency'), typed);

    expect(field('Currency').value).toBe(kept);
  });
});

describe('open points', () => {
  it('name the empty important fields and lead to them', async () => {
    const section = page.querySelector('gen-open-points');
    expect(section?.textContent).toContain('Items');

    await click('From');
    expect(document.activeElement).toBe(field('From'));

    await type(field('From'), 'Brightwater Widgets LLC');
    await type(field('Billed to'), 'Northfield Test Industries Inc.');
    await type(field('Invoice number'), 'INV-1');
    await type(field('Bank account details'), 'Example Bank');
    await type(field('Description', rows()[0]), 'Widget');
    expect(section?.textContent.trim()).toBe('Every important field is filled in.');
  });

  it('count the errors and lead to the first', async () => {
    await type(field('Tax rate'), 'x');
    expect(page.textContent).toContain('1 value needs correction.');
    await type(field('Shipping'), 'x');
    expect(page.textContent).toContain('2 values need correction.');

    await click('Go to the first');
    expect(document.activeElement).toBe(field('Tax rate'));
  });
});

describe('for the shell', () => {
  it('writes the document as filled in', async () => {
    await type(field('Invoice number'), 'INV-1');

    expect(component().toDocument()).toMatchObject({ template: 'invoice/wise-web/0001', invoiceNumber: 'INV-1' });
    expect(component().listErrors()).toStrictEqual([]);
  });

  it('lists the errors by the rows of the form, and leads to the first', async () => {
    await type(field('Shipping'), 'x');
    await type(field('Tax rate'), 'x');
    await click('Add item');
    await type(field('Unit cost', rows()[1]), 'x');

    expect(component().listErrors()).toStrictEqual([['items', 1, 'unitCost'], ['taxRate'], ['shipping']]);
    component().focusFirstError();
    expect(document.activeElement).toBe(field('Unit cost', rows()[1]));
  });

  it('fills in every field from a document', async () => {
    const saved = {
      template: 'invoice/wise-web/0001',
      currency: 'EUR',
      settings: { rounding: 'per-line', dateFormat: 'YYYY-MM-DD' },
      logo: `data:image/png;base64,${pixel}`,
      invoiceNumber: 'INV-1',
      items: [{ description: 'Widget', unitCost: '12.50', quantity: '4' }],
      taxRate: '8.25',
    };
    component().loadDocument(saved);
    await settle();

    expect(component().toDocument()).toStrictEqual(saved);
    expect(field('Currency').value).toBe('EUR - Euro');
    expect(field('Unit cost', rows()[0]).value).toBe('12.50');
    expect(field('Date of issue').value).toBe('');
    expect(page.querySelector('img')?.src).toBe(saved.logo);
  });
});
