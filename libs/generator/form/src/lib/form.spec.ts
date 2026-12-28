import { ChangeDetectionStrategy, Component, computed, type DebugElement, getDebugNode, signal } from '@angular/core';
import { form, validateTree } from '@angular/forms/signals';
import type { FieldProblem } from '@generator/shared';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import {
  createItem,
  CurrencyField,
  findPath,
  InputField,
  ItemsEditor,
  listUsedRows,
  LogoField,
  OpenPoints,
  placeProblems,
  Totals,
} from '../index';
import { OpenForm, pixel } from '../testing';

const itemLabels = { description: 'Description', unitCost: 'Unit cost', quantity: 'Quantity' };

/** Every shared part in one form, as a page puts them together. */
@Component({
  selector: 'gen-test-form',
  imports: [CurrencyField, InputField, ItemsEditor, LogoField, OpenPoints, Totals],
  template: `
    <gen-input-field label="Name" [field]="form.name" important="orders" />
    <gen-input-field label="Phone" kind="tel" [field]="form.phone" />
    <gen-input-field label="Rate" kind="number" unit="%" hint="In percent" [warning]="warning()" [field]="form.rate" />
    <gen-input-field label="Day" kind="date" hint="Prints as 27/12/2026" [field]="form.day" />
    <gen-currency-field label="Currency" [codes]="codes" [field]="form.currency" />
    <gen-logo-field hint="Prints on the right." [field]="form.logo" />
    <gen-items-editor [items]="form.items" [labels]="itemLabels" [printed]="printed()" />
    <gen-totals [lines]="lines" [preliminary]="problems().length > 0" />
    <gen-logo-field name="QR image" [field]="form.code" />
    <gen-open-points documents="orders" [form]="form" [missing]="missing()" [required]="required()" />
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
class TestForm {
  readonly data = signal({
    name: '',
    phone: '',
    rate: '',
    day: '2026-12-27',
    currency: 'USD',
    logo: '',
    code: '',
    items: [createItem()],
  });

  readonly warning = signal('');
  readonly problems = signal<readonly FieldProblem[]>([]);

  readonly form = form(
    this.data,
    (path) => {
      validateTree(path, ({ fieldTree }) => placeProblems(fieldTree, this.problems(), listUsedRows(this.data().items)));
    },
    { name: 'test' },
  );

  readonly isPhoneRequired = signal(false);
  protected readonly required = computed(() =>
    this.isPhoneRequired() ? [{ label: 'Phone', field: this.form.phone }] : [],
  );

  protected readonly codes = ['CHF', 'EUR', 'HUF', 'CAD', 'USD'];
  protected readonly itemLabels = itemLabels;
  protected readonly lines = [
    { label: 'Subtotal', value: '$1' },
    { label: 'Total', value: '$2' },
  ];

  protected readonly printed = computed(() =>
    listUsedRows(this.data().items).map((row) => ({ amount: `amount of row ${String(row + 1)}` })),
  );

  protected readonly missing = computed(() =>
    this.data().name === '' ? [{ label: 'Name', field: this.form.name }] : [],
  );
}

const page = new OpenForm(TestForm);

beforeEach(() => page.open());

function descriptions(): string[] {
  return page.rows().map((row) => page.field('Description', row).value);
}

function amounts(): (string | undefined)[] {
  return page.rows().map((row) => row.querySelector('.amount-value')?.textContent);
}

function logoProblem(): string | undefined {
  return page.element.querySelector('[role="alert"]')?.textContent;
}

function logoState(): string {
  return `${logoProblem() ?? ''} ${page.element.querySelector('img')?.src ?? ''}`;
}

async function report(...problems: readonly FieldProblem[]): Promise<void> {
  page.instance.problems.set(problems);
  await page.settle();
}

describe('a field', () => {
  it('chooses the keyboard of a phone by its kind', () => {
    const modes = ['Name', 'Phone', 'Rate'].map((label) => page.field(label).getAttribute('inputmode'));

    expect(modes).toStrictEqual([null, 'tel', 'decimal']);
  });

  it('warns once an important value was left empty', async () => {
    expect(page.element.textContent).not.toContain('Empty. You can continue');
    await page.type(page.field('Name'), ' ');

    expect(page.element.textContent).toContain('Empty. You can continue, but most orders need it.');
  });
});

it('keeps the hint of a field beside a warning', async () => {
  page.instance.warning.set('Unusually high.');
  await page.settle();

  expect(page.element.querySelector('gen-input-field:has(.warning)')?.textContent).toMatch(
    /Unusually high\.\s+In percent/,
  );
});

it('hides the hint of a date that is wrong or unfinished', async () => {
  expect(page.element.textContent).toContain('Prints as 27/12/2026');

  await report({ path: ['day'], message: 'Wrong' });
  expect(page.element.textContent).not.toContain('Prints as 27/12/2026');
});

describe('totals', () => {
  it('make the last line stand out, and say when they are not final', async () => {
    expect(page.element.querySelector('.total')?.textContent).toContain('$2');
    expect(page.element.textContent).not.toContain('Not final');

    await report({ path: ['rate'], message: 'Wrong' });
    expect(page.element.textContent).toContain('Not final');
  });
});

describe('problems', () => {
  it('appear at the row on the screen, although an unused row before it is not part of the document', async () => {
    await page.click('Add item');
    await page.type(page.field('Unit cost', page.rows()[1]), 'ten');
    expect(amounts()).toStrictEqual(['–', 'amount of row 2']);

    await report({ path: ['items', 0, 'unitCost'], message: 'Must be a number' });

    expect(page.rows()[1]?.querySelector('mat-error')?.textContent).toContain('Must be a number');
    expect(page.rows()[0]?.querySelector('mat-error')).toBeNull();
    expect(amounts()).toStrictEqual(['–', '–']);
  });

  it('belong to the nearest field above when the form lacks their own', async () => {
    await report({ path: ['items', 7, 'colour'], message: 'Unknown' });
    const [problem] = page.instance.form().errorSummary();

    expect(problem && findPath(problem.fieldTree)).toStrictEqual(['items']);
  });

  it('are counted, and lead to the first', async () => {
    await page.type(page.field('Name'), 'Widget');
    expect(page.element.textContent).toContain('Every important field is filled in.');

    await report({ path: ['rate'], message: 'Wrong' });
    expect(page.element.textContent).toContain('1 value needs correction.');
    await report({ path: ['rate'], message: 'Wrong' }, { path: ['phone'], message: 'Wrong' });
    expect(page.element.textContent).toContain('2 values need correction.');

    await page.click('Go to the first');
    expect(document.activeElement).toBe(page.field('Phone'));
  });
});

it('names what most documents need, and leads to an empty important field', async () => {
  expect(page.element.textContent).toContain('but most orders need these:');
  await page.click('Name');

  expect(document.activeElement).toBe(page.field('Name'));
});

it('names an empty required field apart from the wrong values', async () => {
  page.instance.isPhoneRequired.set(true);
  await report({ path: ['phone'], message: 'Must not be empty' });
  expect(page.element.textContent).toContain('there is no PDF without them');
  expect(page.element.textContent).not.toMatch(/needs? correction/);

  await report({ path: ['phone'], message: 'Must not be empty' }, { path: ['rate'], message: 'Wrong' });
  expect(page.element.textContent).toContain('1 value needs correction.');
  await page.click('Go to the first');
  expect(document.activeElement).toBe(page.field('Rate'));
  await page.click('Phone');
  expect(document.activeElement).toBe(page.field('Phone'));
});

it('calls another image than the logo by its own name', () => {
  const group = page.element.querySelector('[role="group"][aria-label="QR image"]');

  expect(group?.textContent).toContain('No QR image');
  expect(page.button('Choose QR image')).toBeDefined();
  expect(group?.querySelector('input')?.ariaLabel).toBe('QR image file');
});

describe('items', () => {
  beforeEach(async () => {
    await page.type(page.field('Description', page.rows()[0]), 'first');
    await page.click('Add item');
    await page.type(page.field('Description', page.rows()[1]), 'second');
  });

  it('change places when one is dropped elsewhere', async () => {
    const list = getDebugNode(page.element.querySelector('ol')) as DebugElement;
    const focus = vi.fn<() => void>();
    const item = { data: { focus } };

    list.triggerEventHandler('cdkDropListDropped', { previousIndex: 1, currentIndex: 1, item });
    expect(descriptions()).toStrictEqual(['first', 'second']);

    list.triggerEventHandler('cdkDropListDropped', { previousIndex: 1, currentIndex: 0, item });
    await page.settle();
    expect(descriptions()).toStrictEqual(['second', 'first']);
    expect(focus).toHaveBeenCalledOnce();
  });

  it('change places from the menu', async () => {
    await page.click('Move item 1');
    expect(page.button('Move up').disabled).toBe(true);
    await page.click('Move down');

    expect(descriptions()).toStrictEqual(['second', 'first']);
    expect(document.activeElement?.ariaLabel).toBe('Move item 2');
  });

  it('move the focus to the next item on Enter, which adds one after the last', async () => {
    for (const row of page.rows()) {
      page.field('Quantity', row).dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
      await page.settle();
    }

    expect(descriptions()).toStrictEqual(['first', 'second', '']);
    expect(document.activeElement).toBe(page.field('Description', page.rows()[2]));
  });

  it.each([1, 2])('come back to their place after removing item %i', async (position) => {
    await page.click(`Remove item ${String(position)}`);
    await page.click(`Undo removing item ${String(position)}`);

    expect(descriptions()).toStrictEqual(['first', 'second']);
    expect(document.activeElement).toBe(page.field('Description', page.rows()[position - 1]));
  });

  it('leave one empty row when the last is removed', async () => {
    await page.click('Remove item 1');
    expect(descriptions()).toStrictEqual(['second']);

    await page.click('Remove item 1');
    expect(descriptions()).toStrictEqual(['']);
    expect(document.activeElement).toBe(page.field('Description', page.rows()[0]));

    await page.click('Undo removing item 1');
    expect(descriptions()).toStrictEqual(['second']);
  });
});

describe('logo', () => {
  const image = Uint8Array.from(atob(pixel), (character) => character.codePointAt(0) ?? 0);

  async function pickLogo(name: string, bytes: Uint8Array<ArrayBuffer>): Promise<void> {
    const picker = page.element.querySelector<HTMLInputElement>('input[type="file"]')!;
    Object.defineProperty(picker, 'files', { value: [new File([bytes], name)], configurable: true });
    const before = logoState();
    picker.dispatchEvent(new Event('change'));
    await vi.waitFor(() => {
      expect(logoState()).not.toBe(before);
    });
    await page.settle();
  }

  it('takes its type from the file and not from its name, and can be removed', async () => {
    await pickLogo('logo.jpg', image);
    expect(page.element.querySelector('img')?.src).toBe(`data:image/png;base64,${pixel}`);

    await page.click('Remove logo');
    expect(page.element.querySelector('img')).toBeNull();
    expect(document.activeElement).toBe(page.button('Choose logo'));
  });

  it('stays when a new file cannot be used', async () => {
    await pickLogo('logo.png', image);
    await pickLogo('broken.png', image.slice(0, 40));

    expect(logoProblem()).toMatch(/^broken\.png: Must be a real PNG file/);
    expect(page.element.querySelector('img')).not.toBeNull();
  });

  it('must be a PNG or JPEG image', async () => {
    await pickLogo('logo.svg', new TextEncoder().encode('<svg/>'));

    expect(logoProblem()).toBe('logo.svg: Must be a PNG or JPEG image');
  });

  it('says when the file cannot be read', async () => {
    vi.spyOn(Blob.prototype, 'arrayBuffer').mockRejectedValueOnce(new Error('deleted'));
    await pickLogo('logo.png', image);

    expect(logoProblem()).toBe('logo.png: Could not be read');
  });

  it('stays without a file when the user cancels', () => {
    page.element.querySelector('input[type="file"]')?.dispatchEvent(new Event('change'));

    expect(page.element.querySelector('img')).toBeNull();
  });
});

describe('currency', () => {
  it.each([
    { typed: 'eur', kept: 'EUR - Euro' },
    { typed: 'forint', kept: 'HUF - Hungarian Forint' },
    { typed: 'dollar', kept: 'USD - US Dollar' },
    { typed: '', kept: 'USD - US Dollar' },
  ])('becomes $kept after typing "$typed" and leaving', async ({ typed, kept }) => {
    await page.type(page.field('Currency'), typed);

    expect(page.field('Currency').value).toBe(kept);
  });
});
