import { ChangeDetectionStrategy, Component, signal } from '@angular/core';
import { form, FormField, validateTree } from '@angular/forms/signals';
import { MatCheckbox } from '@angular/material/checkbox';
import { beforeEach, expect, it } from 'vitest';

import { focusFirstError, OpenPoints, placeProblems } from '../index';
import { OpenForm } from '../testing';

/** A form whose only field is a checkbox. */
@Component({
  selector: 'gen-checkbox-form',
  imports: [FormField, MatCheckbox, OpenPoints],
  template: `
    <mat-checkbox [formField]="form.gift">Gift</mat-checkbox>
    <gen-open-points documents="orders" [form]="form" [missing]="[]" />
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
class CheckboxForm {
  readonly problems = signal([{ path: ['gift'], message: 'Must be false' }]);
  readonly form = form(
    signal({ gift: true }),
    (path) => {
      validateTree(path, ({ fieldTree }) => placeProblems(fieldTree, this.problems()));
    },
    { name: 'test' },
  );
}

const page = new OpenForm(CheckboxForm);

beforeEach(() => page.open());

it('leads to a checkbox with an error', () => {
  focusFirstError(page.instance.form);

  expect(document.activeElement).toBe(page.element.querySelector('input'));
});

it('leads to a checkbox from the open points', async () => {
  page.element.querySelector<HTMLButtonElement>(':scope gen-open-points button')?.click();
  await page.settle();

  expect(document.activeElement).toBe(page.element.querySelector('input'));
});

it('does nothing without an error', async () => {
  page.instance.problems.set([]);
  await page.settle();

  focusFirstError(page.instance.form);

  expect(document.activeElement).toBe(document.body);
});
