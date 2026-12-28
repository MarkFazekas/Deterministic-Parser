import { ChangeDetectionStrategy, Component, computed, signal } from '@angular/core';
import { form, FormField, FormRoot, validateTree } from '@angular/forms/signals';
import { MatCheckbox } from '@angular/material/checkbox';
import { MAT_FORM_FIELD_DEFAULT_OPTIONS } from '@angular/material/form-field';
import { MatFormField, MatHint, MatInput, MatLabel } from '@angular/material/input';
import {
  CurrencyField,
  describeDate,
  focusFirstError,
  InputField,
  listErrors,
  LogoField,
  OpenPoints,
  placeProblems,
  Totals,
} from '@generator/form';
import { currencyCodes, numberLabels, reviewReceipt } from '@generator/invoice-teachable-0001-model';
import type { FieldPath, TemplatePage } from '@generator/shared';

import { labels } from '../labels';
import { createReceipt, fromDocument, type SavedReceipt, toDocument } from '../receipt-data';

/** The fields that a receipt should have, in the order of the form. */
const importantFields = ['schoolName', 'customerName', 'orderNumber', 'productName', 'price'] as const;

/** The form of Invoice / Teachable / 0001, with the amounts that the receipt will print. */
@Component({
  selector: 'gen-teachable-page',
  imports: [
    CurrencyField,
    FormField,
    FormRoot,
    InputField,
    LogoField,
    MatCheckbox,
    MatFormField,
    MatHint,
    MatInput,
    MatLabel,
    OpenPoints,
    Totals,
  ],
  templateUrl: './teachable-page.html',
  styleUrl: './teachable-page.scss',
  providers: [
    { provide: MAT_FORM_FIELD_DEFAULT_OPTIONS, useValue: { appearance: 'outline', subscriptSizing: 'dynamic' } },
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class TeachablePage implements TemplatePage {
  private readonly receipt = signal(createReceipt(new Date()));

  /** Without the logo, which has been checked when it was chosen and takes too long for every key press. */
  private readonly review = computed(() => reviewReceipt(toDocument({ ...this.receipt(), logo: '' })));

  protected readonly form = form(
    this.receipt,
    (path) => {
      validateTree(path, ({ fieldTree }) => placeProblems(fieldTree, this.review().problems));
    },
    { name: 'receipt' },
  );

  protected readonly dates = computed(() => this.review().dates);
  protected readonly describeDate = describeDate;

  protected readonly totals = computed(() => {
    const { price, totals, total } = this.review().amounts;
    return [
      { label: labels.price, value: price },
      ...totals.map(({ name, value }) => ({ label: name, value })),
      { label: `Total (${this.receipt().currency})`, value: total },
    ];
  });

  /** Whether a number is wrong, so that the totals will still change. */
  protected readonly arePreliminary = computed(() =>
    [this.form.price, this.form.discount, this.form.taxRate].some((field) => field().invalid()),
  );

  protected readonly missing = computed(() => {
    const receipt = this.receipt();
    return importantFields
      .map((name) => ({ label: labels[name], field: this.form[name], isEmpty: receipt[name].trim() === '' }))
      .filter(({ isEmpty }) => isEmpty);
  });

  protected readonly labels = labels;
  protected readonly currencyCodes = currencyCodes;
  protected readonly numberLabels = numberLabels;

  /** Lists the wrong values, also an unfinished date, which the data does not show. */
  listErrors(): readonly FieldPath[] {
    return listErrors(this.form);
  }

  /** Leads to the first wrong value. */
  focusFirstError(): void {
    focusFirstError(this.form);
  }

  /** Writes the input document of the receipt as filled in. */
  toDocument(): unknown {
    return toDocument(this.receipt());
  }

  /** Fills in every field from an input document. */
  loadDocument(document: unknown): void {
    this.receipt.set(fromDocument(document as SavedReceipt)); // The shell has checked it.
  }
}
