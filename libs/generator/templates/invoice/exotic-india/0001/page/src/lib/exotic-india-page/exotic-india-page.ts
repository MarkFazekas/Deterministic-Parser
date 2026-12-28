import { ChangeDetectionStrategy, Component, computed, signal } from '@angular/core';
import { form, FormRoot, validateTree } from '@angular/forms/signals';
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
import { currencyCodes, reviewInvoice } from '@generator/invoice-exotic-india-0001-model';
import type { FieldPath, TemplatePage } from '@generator/shared';

import { createInvoice, fromDocument, type SavedInvoice, toDocument } from '../invoice-data';
import { labels } from '../labels';

/** The form of Invoice / Exotic India / 0001, with the amounts that the invoice will print. */
@Component({
  selector: 'gen-exotic-india-page',
  imports: [CurrencyField, FormRoot, InputField, ItemsEditor, LogoField, OpenPoints, Totals],
  templateUrl: './exotic-india-page.html',
  styleUrl: './exotic-india-page.scss',
  providers: [
    { provide: MAT_FORM_FIELD_DEFAULT_OPTIONS, useValue: { appearance: 'outline', subscriptSizing: 'dynamic' } },
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ExoticIndiaPage implements TemplatePage {
  private readonly invoice = signal(createInvoice(new Date()));

  /** Without the logo, which has been checked when it was chosen and takes too long for every key press. */
  private readonly review = computed(() => reviewInvoice(toDocument({ ...this.invoice(), logo: '' })));

  protected readonly form = form(
    this.invoice,
    (path) => {
      validateTree(path, ({ fieldTree }) =>
        placeProblems(fieldTree, this.review().problems, listUsedRows(this.invoice().items)),
      );
    },
    { name: 'invoice' },
  );

  protected readonly amounts = computed(() => this.review().amounts);
  protected readonly issueDate = computed(() => this.review().issueDate);
  protected readonly describeDate = describeDate;

  protected readonly totals = computed(() => {
    const { discount, total } = this.amounts();
    return [
      ...(discount === '' ? [] : [{ label: 'Adjustments (Coupon)', value: discount }]),
      { label: 'Order Total', value: total },
    ];
  });

  /** Whether a number is wrong, so that the total will still change. */
  protected readonly arePreliminary = computed(() => hasWrongNumber(this.form.items) || this.form.discount().invalid());

  protected readonly missing = computed(() => {
    const { invoiceNumber, sellerAddress, billingAddress, items } = this.invoice();
    return [
      { label: labels.invoiceNumber, field: this.form.invoiceNumber, isEmpty: invoiceNumber.trim() === '' },
      { label: labels.sellerAddress, field: this.form.sellerAddress, isEmpty: sellerAddress.trim() === '' },
      { label: labels.billingAddress, field: this.form.billingAddress, isEmpty: billingAddress.trim() === '' },
      { label: labels.items, field: this.form.items, isEmpty: items.every((item) => !isItemUsed(item)) },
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

  /** Writes the input document of the invoice as filled in. */
  toDocument(): unknown {
    return toDocument(this.invoice());
  }

  /** Fills in every field from an input document. */
  loadDocument(document: unknown): void {
    this.invoice.set(fromDocument(document as SavedInvoice)); // The shell has checked it.
  }
}
