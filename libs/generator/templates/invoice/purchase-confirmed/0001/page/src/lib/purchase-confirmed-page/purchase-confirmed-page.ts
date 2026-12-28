import { ChangeDetectionStrategy, Component, computed, signal } from '@angular/core';
import { form, FormRoot, validateTree } from '@angular/forms/signals';
import { MAT_FORM_FIELD_DEFAULT_OPTIONS } from '@angular/material/form-field';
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
import { currencyCodes, reviewReceipt } from '@generator/invoice-purchase-confirmed-0001-model';
import type { FieldPath, TemplatePage } from '@generator/shared';

import { labels } from '../labels';
import { createReceipt, fromDocument, type SavedReceipt, toDocument } from '../receipt-data';

/** The fields that a receipt should have, in the order of the form. */
const importantFields = [
  'sellerName',
  'customerName',
  'invoiceNumber',
  'purchaseDate',
  'productName',
  'price',
] as const;

/** The form of Invoice / Purchase Confirmed / 0001, with the amounts that the receipt will print. */
@Component({
  selector: 'gen-purchase-confirmed-page',
  imports: [CurrencyField, FormRoot, InputField, LogoField, OpenPoints, Totals],
  templateUrl: './purchase-confirmed-page.html',
  styleUrl: './purchase-confirmed-page.scss',
  providers: [
    { provide: MAT_FORM_FIELD_DEFAULT_OPTIONS, useValue: { appearance: 'outline', subscriptSizing: 'dynamic' } },
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PurchaseConfirmedPage implements TemplatePage {
  private readonly receipt = signal(createReceipt(new Date()));

  /** Without the images, which have been checked when they were chosen and take too long for every key press. */
  private readonly review = computed(() =>
    reviewReceipt(toDocument({ ...this.receipt(), logo: '', productImage: '' })),
  );

  protected readonly form = form(
    this.receipt,
    (path) => {
      validateTree(path, ({ fieldTree }) => placeProblems(fieldTree, this.review().problems));
    },
    { name: 'receipt' },
  );

  protected readonly purchaseDate = computed(() => this.review().purchaseDate);
  protected readonly describeDate = describeDate;

  protected readonly totals = computed(() => {
    const { totals, total } = this.review().amounts;
    return [...totals.map(({ name, value }) => ({ label: name, value })), { label: 'Total paid', value: total }];
  });

  /** Whether a number is wrong, so that the totals will still change. */
  protected readonly arePreliminary = computed(() =>
    [this.form.price, this.form.discount, this.form.discountRate, this.form.taxRate].some((field) => field().invalid()),
  );

  protected readonly missing = computed(() => {
    const receipt = this.receipt();
    return importantFields
      .map((name) => ({ label: labels[name], field: this.form[name], isEmpty: receipt[name].trim() === '' }))
      .filter(({ isEmpty }) => isEmpty);
  });

  protected readonly labels = labels;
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
