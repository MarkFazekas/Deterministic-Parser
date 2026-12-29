import { Component, signal } from '@angular/core';
import { form, FormRoot, validateTree } from '@angular/forms/signals';
import { placeProblems } from '@generator/form';
import { OpenForm } from '@generator/form/testing';
import type { FieldProblem } from '@generator/shared';
import { beforeEach, describe, expect, it } from 'vitest';

import { createItem, DatesFields, emptyTexts, fromDocumentItems, InvoiceSections, toDocumentParts } from '../../index';

/** Shows the shared parts as the page of a version does. */
@Component({
  selector: 'gen-test-page',
  imports: [DatesFields, FormRoot, InvoiceSections],
  template: `
    <form [formRoot]="form">
      <gen-dates-fields [dates]="dates" [form]="form" />
      <gen-invoice-sections [amounts]="amounts" [form]="form" [isReferenceMissing]="isReferenceMissing()">
        <p class="own">Of the page</p>
      </gen-invoice-sections>
    </form>
  `,
})
class TestPage {
  readonly invoice = signal({ ...emptyTexts, currency: 'HUF', items: [createItem()] });
  readonly problems = signal<readonly FieldProblem[]>([]);
  readonly isReferenceMissing = signal(true);
  protected readonly form = form(
    this.invoice,
    (path) => {
      validateTree(path, ({ fieldTree }) => placeProblems(fieldTree, this.problems()));
    },
    { name: 'test' },
  );
  protected readonly dates = { issueDate: '2028. 10. 04.', fulfilmentDate: '', dueDate: '' };
  protected readonly amounts = {
    items: [],
    vatGroups: [{ name: '20% VAT:', vat: '290 Ft' }],
    net: '1 451 Ft',
    total: '1 741 Ft',
  };
}

const page = new OpenForm(TestPage);

beforeEach(() => page.open());

const typed = {
  'Issue date': '2028-10-04',
  'Fulfilment date': '2028-10-06',
  'Due date': '2028-10-31',
  'Payment method': 'Cash',
  'Seller name': 'Riverside Paddles',
  'Seller address': 'Sample City',
  'Seller VAT ID': '00000014-0-00',
  'Company registration number': '00-00-000014',
  'Seller EU VAT ID': 'EX00000014',
  'Bank account number': '00000000-00000014',
  IBAN: 'EX00',
  'Bank name': 'Example Bank',
  'SWIFT or BIC': 'EXAMPLE0',
  'Buyer name': 'Casey Example',
  'Buyer address': 'Test Springs',
  'Buyer VAT ID': '00000200-0-00',
  Comment: 'Wave.',
  'Legal note': 'Printed with care.',
  'Service note': 'Example Billing prints it.',
};

it('has a field for every text that the versions share', async () => {
  for (const [label, value] of Object.entries(typed)) {
    await page.type(page.field(label), value);
  }

  const { items, ...texts } = toDocumentParts(page.instance.invoice());
  expect(items).toStrictEqual([{}]);
  expect(new Set(Object.values(texts))).toStrictEqual(new Set(['HUF', ...Object.values(typed)]));
  expect(page.element.textContent).toContain('2028. 10. 04.');
});

it('shows what the page adds beside the buyer', () => {
  expect(page.element.querySelector(':scope section:has(#buyer-heading) .own')).not.toBeNull();
});

describe('totals', () => {
  it('are those of the document', () => {
    const totals = page.element.querySelector('dl')?.textContent ?? '';

    expect(totals).toMatch(/Net total\s*1 451 Ft\s*20% VAT\s*290 Ft\s*Total due\s*1 741 Ft/);
    expect(page.element.textContent).not.toContain('Not final');
  });

  it('are not final with a wrong number', async () => {
    page.instance.problems.set([{ path: ['items', 0, 'vatRate'], message: 'Must be a number' }]);
    await page.settle();

    expect(page.element.textContent).toContain('Not final');
  });
});

it('names the empty important fields, and the earlier document only if the page asks for it', async () => {
  const openPoints = page.element.querySelector('gen-open-points');
  expect(openPoints?.textContent).toContain('Number of the earlier document');
  expect(openPoints?.textContent).toContain('Items');

  page.instance.isReferenceMissing.set(false);
  await page.settle();

  expect(openPoints?.textContent).not.toContain('Number of the earlier document');
});

it('adds and removes items, with the focus on the next one', async () => {
  await page.click('Add item');
  expect(document.activeElement).toBe(page.field('Description', page.rows()[1]));

  await page.click('Remove item 1');
  expect(document.activeElement).toBe(page.field('Description', page.rows()[0]));
  await page.click('Remove item 1');
  expect(page.rows()).toHaveLength(0);
  expect(document.activeElement).toBe(page.button('Add item'));
});

it('writes and reads the items of a document', () => {
  const items = [{ ...createItem(), quantity: ' -2. ', unitCost: '483,5', vatRate: '20,' }];

  expect(toDocumentParts({ ...emptyTexts, items }).items).toStrictEqual([
    { quantity: '-2', unitCost: '483.5', vatRate: '20' },
  ]);
  expect(fromDocumentItems([{ unit: 'pcs' }])).toStrictEqual([{ ...createItem(), unit: 'pcs' }]);
  expect(fromDocumentItems()).toStrictEqual([]);
});
