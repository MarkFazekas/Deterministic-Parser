import { ChangeDetectionStrategy, Component, computed, input, signal } from '@angular/core';
import type { FieldTree } from '@angular/forms/signals';
import { MatAutocomplete, MatAutocompleteTrigger, MatOption } from '@angular/material/autocomplete';
import { MatFormField, MatHint, MatInput, MatLabel } from '@angular/material/input';
import type { CurrencyCode } from '@generator/shared';

import { findCurrencies, labelCurrency } from '../currencies';

/** Finds a currency by code or name. The field always keeps a valid one: other text disappears when the user leaves. */
@Component({
  selector: 'gen-currency-field',
  imports: [MatAutocomplete, MatAutocompleteTrigger, MatFormField, MatHint, MatInput, MatLabel, MatOption],
  templateUrl: './currency-field.html',
  styleUrl: './currency-field.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CurrencyField {
  readonly field = input.required<FieldTree<CurrencyCode>>();

  protected readonly query = signal('');
  protected readonly options = computed(() => findCurrencies(this.query()));
  protected readonly selectedLabel = computed(() => labelCurrency(this.field()().value()));
  protected readonly labelCurrency = labelCurrency;

  protected select(code: CurrencyCode): void {
    this.field()().value.set(code);
    this.query.set('');
  }

  /** Takes a complete code or the only match, so that typing `eur` and Tab is enough. */
  protected leave(textField: HTMLInputElement): void {
    const typed = this.query().trim().toUpperCase();
    const options = this.options();
    const match = options.length === 1 ? options[0] : options.find(({ code }) => code === typed);
    this.select(match?.code ?? this.field()().value());
    textField.value = this.selectedLabel();
  }
}
