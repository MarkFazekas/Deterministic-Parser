import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import type { FieldTree } from '@angular/forms/signals';
import { InputField, Totals } from '@generator/form';

import { paymentLabels } from '../labels';
import type { emptyPaymentAmounts } from '../payment-data';

/** The section of a form with what was paid beside the items, and with the amounts as they are printed. */
@Component({
  selector: 'gen-amounts-fields',
  imports: [InputField, Totals],
  templateUrl: './amounts-fields.html',
  styleUrl: './amounts-fields.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class AmountsFields {
  readonly form = input.required<Readonly<Record<keyof typeof emptyPaymentAmounts, FieldTree<string>>>>();
  readonly currency = input.required<string>();
  /** The calculated amounts as they are printed. */
  readonly totals = input.required<readonly { readonly name: string; readonly value: string }[]>();
  /** Whether a number is wrong, so that the amounts will still change. */
  readonly preliminary = input.required<boolean>();

  protected readonly labels = paymentLabels;
  protected readonly lines = computed(() => this.totals().map(({ name, value }) => ({ label: name, value })));
}
