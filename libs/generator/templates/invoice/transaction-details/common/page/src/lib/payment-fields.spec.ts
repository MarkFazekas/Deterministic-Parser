import { Component, signal } from '@angular/core';
import { form, FormRoot } from '@angular/forms/signals';
import { OpenForm } from '@generator/form/testing';
import { beforeEach, expect, it } from 'vitest';

import {
  AmountsFields,
  emptyPaymentAmounts,
  emptyPaymentTexts,
  itemLabels,
  PartiesFields,
  readAmounts,
} from '../index';

/** Shows the shared sections as the page of a version does. */
@Component({
  selector: 'gen-test-page',
  imports: [AmountsFields, FormRoot, PartiesFields],
  template: `
    <form [formRoot]="form">
      <gen-parties-fields [form]="form" />
      <gen-amounts-fields currency="KWD" [form]="form" [preliminary]="true" [totals]="totals" />
    </form>
  `,
})
class TestPage {
  readonly payment = signal({ ...emptyPaymentTexts, ...emptyPaymentAmounts });
  protected readonly form = form(this.payment);
  protected readonly totals = [{ name: 'Net Amount', value: '-5,000 KWD' }];
}

const page = new OpenForm(TestPage);

beforeEach(() => page.open());

it('has a field for everything about the buyer, the seller and the amounts', async () => {
  const typed = {
    'Billing address': 'Northfield Test Industries Inc.',
    'Address status': 'Confirmed',
    'Seller name': 'Brightwater Art School',
    'Seller status': 'Verified',
    'Seller website': 'https://example.com',
    'Seller email': 'hello@example.com',
    'Seller phone': '+1 555 0100',
    'Sales tax': '1,5',
    Shipping: '2',
    Handling: '3',
    Insurance: '4',
    Discount: '6',
    'Transaction fee': '7',
  };
  for (const [label, value] of Object.entries(typed)) {
    await page.type(page.field(label), value);
  }

  const values = Object.values(page.instance.payment()).filter((value) => value !== '');
  expect(new Set(values)).toStrictEqual(new Set(Object.values(typed)));
  expect(readAmounts(page.instance.payment())).toMatchObject({ salesTax: '1.5', fee: '7' });
});

it('shows the amounts as they are printed, and that they are not final', () => {
  expect(page.element.querySelector('dl')?.textContent).toContain('Net Amount');
  expect(page.element.querySelector('dl')?.textContent).toContain('-5,000 KWD');
  expect(page.element.textContent).toContain('Not final');
});

it('names the fields of an item', () => {
  expect(itemLabels.productNumber).toBe('Item ID');
});
