import { ChangeDetectionStrategy, Component, computed, signal } from '@angular/core';
import { form, FormRoot, validateTree } from '@angular/forms/signals';
import { MAT_FORM_FIELD_DEFAULT_OPTIONS } from '@angular/material/form-field';
import {
  CurrencyField,
  describeDate,
  focusFirstError,
  InputField,
  listErrors,
  OpenPoints,
  placeProblems,
  Totals,
} from '@generator/form';
import { currencyCodes, formatDate, reviewInvoice } from '@generator/invoice-postal-services-0001-model';
import type { FieldPath, TemplatePage } from '@generator/shared';

import { createInvoice, fromDocument, type SavedInvoice, toDocument } from '../invoice-data';
import { ItemsList } from '../items-list/items-list';
import { labels } from '../labels';
import { OfficesList } from '../offices-list/offices-list';

/** The form of Invoice / Postal Services / 0001, with the amounts that the invoice will print. */
@Component({
  selector: 'gen-postal-services-page',
  imports: [CurrencyField, FormRoot, InputField, ItemsList, OfficesList, OpenPoints, Totals],
  templateUrl: './postal-services-page.html',
  styleUrl: './postal-services-page.scss',
  providers: [
    { provide: MAT_FORM_FIELD_DEFAULT_OPTIONS, useValue: { appearance: 'outline', subscriptSizing: 'dynamic' } },
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PostalServicesPage implements TemplatePage {
  private readonly invoice = signal(createInvoice(new Date()));

  private readonly review = computed(() => reviewInvoice(toDocument(this.invoice())));

  protected readonly form = form(
    this.invoice,
    (path) => {
      validateTree(path, ({ fieldTree }) => placeProblems(fieldTree, this.review().problems));
    },
    { name: 'invoice' },
  );

  protected readonly totals = computed(() => {
    const { total, officeTotal } = this.review().amounts;
    const currency = this.form.currency().value();
    return [
      { label: 'Net', value: `${total.net} ${currency}` },
      { label: 'VAT', value: `${total.vat} ${currency}` },
      { label: 'Total', value: `${total.gross} ${currency}` },
      ...(this.form.offices.length === 0 ? [] : [{ label: 'Net of all days', value: `${officeTotal} ${currency}` }]),
    ];
  });

  /** Whether a number is wrong, so that the totals will still change. */
  protected readonly arePreliminary = computed(() =>
    [
      ...[...this.form.items].flatMap((item) => [item.quantity, item.unitPrice, item.pricePer, item.vatRate]),
      ...[...this.form.offices].flatMap(({ days }) => [...days]).map(({ amount }) => amount),
    ].some((field) => field().invalid()),
  );

  protected readonly missing = computed(() => {
    const { invoiceNumber, issueDate, dueDate, sellerName, buyerName, items } = this.invoice();
    return [
      { label: labels.invoiceNumber, field: this.form.invoiceNumber, isEmpty: invoiceNumber.trim() === '' },
      { label: labels.issueDate, field: this.form.issueDate, isEmpty: issueDate === '' },
      { label: labels.dueDate, field: this.form.dueDate, isEmpty: dueDate === '' },
      { label: labels.sellerName, field: this.form.sellerName, isEmpty: sellerName.trim() === '' },
      { label: labels.buyerName, field: this.form.buyerName, isEmpty: buyerName.trim() === '' },
      {
        label: labels.items,
        field: this.form.items,
        isEmpty: items.every(({ description }) => description.trim() === ''),
      },
    ].filter(({ isEmpty }) => isEmpty);
  });

  protected readonly labels = labels;
  protected readonly currencyCodes = currencyCodes;

  /** Says how a date prints. */
  protected describe(isoDate: string): string {
    return describeDate(isoDate, formatDate(isoDate));
  }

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
