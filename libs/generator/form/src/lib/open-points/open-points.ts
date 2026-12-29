import { NgTemplateOutlet } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import type { ReadonlyFieldTree } from '@angular/forms/signals';
import { MatButton } from '@angular/material/button';

import { focusField } from '../find-field';

/** An important field that is still empty, or a list or group without any value. */
interface EmptyField {
  readonly label: string;
  readonly field: ReadonlyFieldTree<unknown>;
}

/** Lists what is wrong or still empty in the whole form, and leads to it. Only a required field blocks something when it is empty. */
@Component({
  selector: 'gen-open-points',
  imports: [MatButton, NgTemplateOutlet],
  templateUrl: './open-points.html',
  styleUrl: './open-points.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class OpenPoints {
  readonly form = input.required<ReadonlyFieldTree<unknown>>();
  readonly missing = input.required<readonly EmptyField[]>();

  /** The empty fields without which the template makes no document. They are errors of the form too. */
  readonly required = input<readonly EmptyField[]>([]);

  /** What the form makes, in the plural, such as `invoices`. */
  readonly documents = input.required<string>();

  protected readonly errors = computed(() => this.form()().errorSummary());

  /** The errors that the user has made, unlike a required field that is still empty. */
  private readonly wrong = computed(() => {
    const emptyFields = new Set(this.required().map(({ field }) => field));
    return this.errors().filter(({ fieldTree }) => !emptyFields.has(fieldTree));
  });

  protected readonly wrongCount = computed(() => this.wrong().length);

  protected focusFirstWrong(): void {
    focusField(this.wrong()[0]?.fieldTree);
  }
}
