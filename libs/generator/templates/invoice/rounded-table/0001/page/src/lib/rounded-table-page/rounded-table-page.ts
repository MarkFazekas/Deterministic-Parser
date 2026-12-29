import { ChangeDetectionStrategy, Component, computed, signal } from '@angular/core';
import { form, FormField, FormRoot, validateTree } from '@angular/forms/signals';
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
import { currencyCodes, reviewInvoice } from '@generator/invoice-rounded-table-0001-model';
import type { FieldPath, TemplatePage } from '@generator/shared';

import { createInvoice, fromDocument, type SavedInvoice, toDocument } from '../invoice-data';
import { ItemsList } from '../items-list/items-list';
import { labels } from '../labels';

/** The form of Invoice / Rounded Table / 0001, with the amounts that the invoice will print. */
@Component({
  selector: 'gen-rounded-table-page',
  imports: [
    CurrencyField,
    FormField,
    FormRoot,
    InputField,
    ItemsList,
    LogoField,
    MatFormField,
    MatHint,
    MatInput,
    MatLabel,
    OpenPoints,
    Totals,
  ],
  templateUrl: './rounded-table-page.html',
  styleUrl: './rounded-table-page.scss',
  providers: [
    { provide: MAT_FORM_FIELD_DEFAULT_OPTIONS, useValue: { appearance: 'outline', subscriptSizing: 'dynamic' } },
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class RoundedTablePage implements TemplatePage {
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

  protected readonly isCredit = computed(() => this.invoice().settings.invoiceKind === 'credit-invoice');

  protected readonly totals = computed(() => {
    const { net, taxRate, tax, total } = this.review().amounts;
    return [
      { label: 'Total excl. VAT', value: net },
      { label: `VAT ${taxRate}`, value: tax },
      { label: 'Total incl. VAT', value: total },
    ];
  });

  /** Whether a number is wrong, so that the totals will still change. */
  protected readonly arePreliminary = computed(
    () =>
      this.form.shipping().invalid() ||
      this.form.taxRate().invalid() ||
      [...this.form.items].some((item) => [item.quantity, item.unitCost, item.tax].some((field) => field().invalid())),
  );

  protected readonly missing = computed(() => {
    const { invoiceNumber, originalInvoiceNumber, issueDate, sellerName, customerName, items } = this.invoice();
    return [
      { label: labels.invoiceNumber, field: this.form.invoiceNumber, isEmpty: invoiceNumber.trim() === '' },
      {
        label: labels.originalInvoiceNumber,
        field: this.form.originalInvoiceNumber,
        isEmpty: this.isCredit() && originalInvoiceNumber.trim() === '',
      },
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
