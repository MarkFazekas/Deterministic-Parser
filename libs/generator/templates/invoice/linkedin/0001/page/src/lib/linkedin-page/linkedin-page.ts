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
import { currencyCodes, reviewInvoice } from '@generator/invoice-linkedin-0001-model';
import type { FieldPath, TemplatePage } from '@generator/shared';

import { createInvoice, fromDocument, type SavedInvoice, toDocument } from '../invoice-data';
import { labels } from '../labels';

/** The fields outside the items that an invoice should have, in the order of the form. */
const importantFields = ['invoiceNumber', 'effectiveDate', 'sellerName', 'customerName'] as const;

/** The form of Invoice / LinkedIn / 0001, with the amounts that the invoice will print. */
@Component({
  selector: 'gen-linkedin-page',
  imports: [CurrencyField, FormRoot, InputField, ItemsEditor, LogoField, OpenPoints, Totals],
  templateUrl: './linkedin-page.html',
  styleUrl: './linkedin-page.scss',
  providers: [
    { provide: MAT_FORM_FIELD_DEFAULT_OPTIONS, useValue: { appearance: 'outline', subscriptSizing: 'dynamic' } },
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class LinkedinPage implements TemplatePage {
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
  protected readonly dates = computed(() => this.review().dates);
  protected readonly describeDate = describeDate;

  protected readonly totals = computed(() => {
    const { subtotal, taxRate, tax, total, balance } = this.amounts();
    return [
      { label: 'Subtotal', value: subtotal },
      { label: `VAT ${taxRate}`, value: tax },
      { label: 'Total', value: total },
      { label: 'Payment', value: total },
      { label: 'Balance', value: balance },
    ];
  });

  /** Whether a number is wrong, so that the totals will still change. */
  protected readonly arePreliminary = computed(
    () => hasWrongNumber(this.form.items) || this.form.discount().invalid() || this.form.taxRate().invalid(),
  );

  protected readonly offerWarning = computed(() => {
    const { offerEndDate, renewalPrice } = this.invoice();
    return offerEndDate !== '' && renewalPrice.trim() === '' ? 'Prints only with the price of each later month.' : '';
  });

  protected readonly missing = computed(() => {
    const invoice = this.invoice();
    return [
      ...importantFields.map((name) => ({
        label: labels[name],
        field: this.form[name],
        isEmpty: invoice[name].trim() === '',
      })),
      { label: labels.items, field: this.form.items, isEmpty: invoice.items.every((item) => !isItemUsed(item)) },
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
