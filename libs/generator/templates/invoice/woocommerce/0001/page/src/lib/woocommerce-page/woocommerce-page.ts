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
import { currencyCodes, reviewInvoice } from '@generator/invoice-woocommerce-0001-model';
import type { FieldPath, TemplatePage } from '@generator/shared';

import { createInvoice, fromDocument, type SavedInvoice, toDocument } from '../invoice-data';
import { ItemsList } from '../items-list/items-list';
import { labels } from '../labels';

/** The form of Invoice / WooCommerce / 0001, with the amounts that the invoice will print. */
@Component({
  selector: 'gen-woocommerce-page',
  imports: [CurrencyField, FormRoot, InputField, ItemsList, LogoField, OpenPoints, Totals],
  templateUrl: './woocommerce-page.html',
  styleUrl: './woocommerce-page.scss',
  providers: [
    { provide: MAT_FORM_FIELD_DEFAULT_OPTIONS, useValue: { appearance: 'outline', subscriptSizing: 'dynamic' } },
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class WoocommercePage implements TemplatePage {
  private readonly invoice = signal(createInvoice(new Date()));

  /** Without the logo, which has been checked when it was chosen and takes too long for every key press. */
  private readonly review = computed(() => reviewInvoice(toDocument({ ...this.invoice(), logo: '' })));

  protected readonly form = form(
    this.invoice,
    (path) => {
      validateTree(path, ({ fieldTree }) => placeProblems(fieldTree, this.review().problems));
    },
    { name: 'invoice' },
  );

  protected readonly dates = computed(() => this.review().dates);
  protected readonly describeDate = describeDate;

  protected readonly totals = computed(() => {
    const { total } = this.review().amounts;
    return [
      { label: 'Subtotal', value: total },
      { label: 'Total', value: total },
    ];
  });

  /** Whether a price is wrong, so that the totals will still change. */
  protected readonly arePreliminary = computed(() => [...this.form.items].some((item) => item.price().invalid()));

  protected readonly missing = computed(() => {
    const { invoiceNumber, issueDate, sellerName, customerName, items } = this.invoice();
    return [
      { label: labels.invoiceNumber, field: this.form.invoiceNumber, isEmpty: invoiceNumber.trim() === '' },
      { label: labels.issueDate, field: this.form.issueDate, isEmpty: issueDate === '' },
      { label: labels.sellerName, field: this.form.sellerName, isEmpty: sellerName.trim() === '' },
      { label: labels.customerName, field: this.form.customerName, isEmpty: customerName.trim() === '' },
      {
        label: labels.items,
        field: this.form.items,
        isEmpty: items.every(({ description }) => description.trim() === ''),
      },
    ].filter(({ isEmpty }) => isEmpty);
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

  /** Writes the input document of the invoice as filled in. */
  toDocument(): unknown {
    return toDocument(this.invoice());
  }

  /** Fills in every field from an input document. */
  loadDocument(document: unknown): void {
    this.invoice.set(fromDocument(document as SavedInvoice)); // The shell has checked it.
  }
}
