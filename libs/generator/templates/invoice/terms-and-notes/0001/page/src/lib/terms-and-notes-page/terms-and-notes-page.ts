import { ChangeDetectionStrategy, Component, computed, signal } from '@angular/core';
import { form, FormField, FormRoot, validateTree } from '@angular/forms/signals';
import { MatCheckbox } from '@angular/material/checkbox';
import { MAT_FORM_FIELD_DEFAULT_OPTIONS } from '@angular/material/form-field';
import {
  CurrencyField,
  describeDate,
  focusFirstError,
  hasWrongNumber,
  InputField,
  isItemUsed,
  ItemsEditor,
  listErrors,
  listUsedRows,
  LogoField,
  OpenPoints,
  placeProblems,
  Totals,
} from '@generator/form';
import { currencyCodes, reviewReceipt } from '@generator/invoice-terms-and-notes-0001-model';
import type { FieldPath, TemplatePage } from '@generator/shared';

import { labels } from '../labels';
import { createReceipt, fromDocument, type SavedReceipt, toDocument } from '../receipt-data';

/** The fields outside the items that a receipt should have, in the order of the form. */
const importantFields = ['receiptNumber', 'paidDate', 'sellerName', 'customerName'] as const;

/** The form of Invoice / Terms and Notes / 0001, with the amounts that the receipt will print. */
@Component({
  selector: 'gen-terms-and-notes-page',
  imports: [CurrencyField, FormField, FormRoot, InputField, ItemsEditor, LogoField, MatCheckbox, OpenPoints, Totals],
  templateUrl: './terms-and-notes-page.html',
  styleUrl: './terms-and-notes-page.scss',
  providers: [
    { provide: MAT_FORM_FIELD_DEFAULT_OPTIONS, useValue: { appearance: 'outline', subscriptSizing: 'dynamic' } },
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class TermsAndNotesPage implements TemplatePage {
  private readonly receipt = signal(createReceipt(new Date()));

  /** Without the logo, which has been checked when it was chosen and takes too long for every key press. */
  private readonly review = computed(() => reviewReceipt(toDocument({ ...this.receipt(), logo: '' })));

  protected readonly form = form(
    this.receipt,
    (path) => {
      validateTree(path, ({ fieldTree }) =>
        placeProblems(fieldTree, this.review().problems, listUsedRows(this.receipt().items)),
      );
    },
    { name: 'receipt' },
  );

  protected readonly amounts = computed(() => this.review().amounts);
  protected readonly paidDate = computed(() => this.review().paidDate);
  protected readonly describeDate = describeDate;

  protected readonly totals = computed(() => {
    const { totals, total } = this.amounts();
    return [
      ...totals.map(({ name, value }) => ({ label: name, value })),
      { label: `Amount Paid (${this.receipt().currency})`, value: total },
    ];
  });

  /** Whether a number is wrong, so that the totals will still change. */
  protected readonly arePreliminary = computed(() => hasWrongNumber(this.form.items) || this.form.discount().invalid());

  protected readonly missing = computed(() => {
    const receipt = this.receipt();
    return [
      ...importantFields.map((name) => ({
        label: labels[name],
        field: this.form[name],
        isEmpty: receipt[name].trim() === '',
      })),
      { label: labels.items, field: this.form.items, isEmpty: receipt.items.every((item) => !isItemUsed(item)) },
    ].filter(({ isEmpty }) => isEmpty);
  });

  protected readonly labels = labels;
  protected readonly itemLabels = {
    description: labels['items[].description'],
    unitCost: labels['items[].unitCost'],
    quantity: labels['items[].quantity'],
  };
  protected readonly currencyCodes = currencyCodes;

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
