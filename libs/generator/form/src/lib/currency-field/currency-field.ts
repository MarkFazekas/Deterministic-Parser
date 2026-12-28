import { LiveAnnouncer } from '@angular/cdk/a11y';
import {
  ChangeDetectionStrategy,
  Component,
  computed,
  inject,
  input,
  signal,
  type WritableSignal,
} from '@angular/core';
import { MatAutocomplete, MatAutocompleteTrigger, MatOption } from '@angular/material/autocomplete';
import { MatFormField, MatHint, MatInput, MatLabel } from '@angular/material/input';

import { findCurrencies, labelCurrency } from './currencies';

/** Finds a currency by code or name. The field always keeps a valid one: other text disappears when the user leaves. */
@Component({
  selector: 'gen-currency-field',
  imports: [MatAutocomplete, MatAutocompleteTrigger, MatFormField, MatHint, MatInput, MatLabel, MatOption],
  templateUrl: './currency-field.html',
  styleUrl: './currency-field.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CurrencyField<Code extends string> {
  private readonly announcer = inject(LiveAnnouncer);

  readonly label = input.required<string>();
  /** The field of the form, as far as it is needed. `FieldTree` cannot be written to for a type that is not known. */
  readonly field = input.required<() => { readonly value: WritableSignal<Code> }>();
  /** The codes to choose from. */
  readonly codes = input.required<readonly Code[]>();

  protected readonly query = signal('');
  /** Text that the user left without choosing a currency. */
  protected readonly unmatched = signal('');
  protected readonly options = computed(() => findCurrencies(this.codes(), this.query()));
  protected readonly selectedLabel = computed(() => labelCurrency(this.field()().value()));
  protected readonly labelCurrency = labelCurrency;

  protected select(code: Code): void {
    this.field()().value.set(code);
    this.query.set('');
    this.unmatched.set('');
  }

  /** Takes a complete code or the only match, so that typing `eur` and Tab is enough. */
  protected leave(textField: HTMLInputElement): void {
    const text = this.query().trim();
    const typed = text.toUpperCase();
    const options = this.options();
    const match = options.length === 1 ? options[0] : options.find(({ code }) => code === typed);
    this.select(match?.code ?? this.field()().value());
    textField.value = this.selectedLabel();
    if (match !== undefined || text === '') {
      return;
    }
    this.unmatched.set(text);
    void this.announcer.announce(`No currency chosen for ${text}. It is still ${this.selectedLabel()}.`);
  }
}
