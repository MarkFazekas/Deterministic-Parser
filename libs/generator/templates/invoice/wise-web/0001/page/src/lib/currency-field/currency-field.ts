import { LiveAnnouncer } from '@angular/cdk/a11y';
import { ChangeDetectionStrategy, Component, computed, inject, input, signal } from '@angular/core';
import type { FieldTree } from '@angular/forms/signals';
import { MatAutocomplete, MatAutocompleteTrigger, MatOption } from '@angular/material/autocomplete';
import { MatFormField, MatHint, MatInput, MatLabel } from '@angular/material/input';
import type { CurrencyCode } from '@generator/invoice-wise-web-0001-model';

import { findCurrencies, labelCurrency } from '../currencies';
import { labels } from '../labels';

/** Finds a currency by code or name. The field always keeps a valid one: other text disappears when the user leaves. */
@Component({
  selector: 'gen-currency-field',
  imports: [MatAutocomplete, MatAutocompleteTrigger, MatFormField, MatHint, MatInput, MatLabel, MatOption],
  templateUrl: './currency-field.html',
  styleUrl: './currency-field.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CurrencyField {
  private readonly announcer = inject(LiveAnnouncer);

  readonly field = input.required<FieldTree<CurrencyCode>>();

  protected readonly label = labels.currency;
  protected readonly query = signal('');
  /** Text that the user left without choosing a currency. */
  protected readonly unmatched = signal('');
  protected readonly options = computed(() => findCurrencies(this.query()));
  protected readonly selectedLabel = computed(() => labelCurrency(this.field()().value()));
  protected readonly labelCurrency = labelCurrency;

  protected select(code: CurrencyCode): void {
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
