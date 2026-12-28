import { CdkTextareaAutosize } from '@angular/cdk/text-field';
import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { type FieldTree, FormField } from '@angular/forms/signals';
import { MatError, MatFormField, MatHint, MatInput, MatLabel, MatSuffix } from '@angular/material/input';

/** What a field takes; `lines` grows with its text. The last three only choose the keyboard of a phone. */
type FieldKind = 'text' | 'lines' | 'number' | 'date' | 'email' | 'tel' | 'url';

/** The keyboard that a phone shows, where the usual one does not fit. */
const inputModes: Partial<Record<FieldKind, string>> = { number: 'decimal', email: 'email', tel: 'tel', url: 'url' };

/** One labelled field of a form, with its error, or a warning if it matters and was left empty. */
@Component({
  selector: 'gen-input-field',
  imports: [CdkTextareaAutosize, FormField, MatError, MatFormField, MatHint, MatInput, MatLabel, MatSuffix],
  templateUrl: './input-field.html',
  styleUrl: './input-field.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class InputField {
  readonly label = input.required<string>();
  readonly field = input.required<FieldTree<string>>();
  readonly kind = input<FieldKind>('text');
  /** Whether `lines` start with the height of a single one. */
  readonly compact = input(false);
  /** A unit after the value. */
  readonly unit = input('');
  readonly hint = input('');
  /** What is odd about the value, although it is not wrong. */
  readonly warning = input('');
  /** What the form makes, in the plural, such as `invoices`, if the user should be warned when the field is left empty. */
  readonly important = input('');

  protected readonly inputMode = computed(() => inputModes[this.kind()]);

  /** Only a date can be wrong without a message of the model, because the browser holds half a date back. */
  protected readonly error = computed(() => {
    const [error] = this.field()().errors();
    return error && (error.message ?? 'Must be an existing date');
  });

  /** While a part of a date is missing, the field keeps the date before, which its hint and warning describe. */
  protected readonly isUnfinishedDate = computed(() => this.kind() === 'date' && this.field()().invalid());

  protected readonly isMissing = computed(() => {
    const { value, touched } = this.field()();
    return this.important() !== '' && touched() && value().trim() === '';
  });

  protected readonly notice = computed(() =>
    this.isMissing() ? `Empty. You can continue, but most ${this.important()} need it.` : this.warning(),
  );
}
