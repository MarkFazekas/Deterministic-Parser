import { CdkTextareaAutosize } from '@angular/cdk/text-field';
import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { type FieldTree, FormField } from '@angular/forms/signals';
import { MatError, MatFormField, MatHint, MatInput, MatLabel, MatSuffix } from '@angular/material/input';

/** What a field takes; `lines` grows with its text. */
type FieldKind = 'text' | 'lines' | 'number' | 'date';

/** One labelled field of the invoice, with its error, or a warning if it matters and was left empty. */
@Component({
  selector: 'gen-invoice-field',
  imports: [CdkTextareaAutosize, FormField, MatError, MatFormField, MatHint, MatInput, MatLabel, MatSuffix],
  templateUrl: './invoice-field.html',
  styleUrl: './invoice-field.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class InvoiceField {
  readonly label = input.required<string>();
  readonly field = input.required<FieldTree<string>>();
  readonly kind = input<FieldKind>('text');
  /** Whether `lines` start with the height of a single one. */
  readonly compact = input(false);
  /** A unit after the value. */
  readonly unit = input('');
  readonly hint = input('');
  /** Whether to warn when the user leaves the field empty. */
  readonly important = input(false);

  protected readonly inputMode = computed(() => (this.kind() === 'number' ? 'decimal' : null));

  /** Only a date can be wrong without a message of the model, because the browser holds half a date back. */
  protected readonly error = computed(() => {
    const [error] = this.field()().errors();
    return error && (error.message ?? 'Must be an existing date');
  });

  protected readonly isMissing = computed(() => {
    const { value, touched } = this.field()();
    return this.important() && touched() && value().trim() === '';
  });
}
