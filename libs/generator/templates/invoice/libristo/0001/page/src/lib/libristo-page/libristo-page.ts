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
import { currencyCodes, formatDate, reviewInvoice } from '@generator/invoice-libristo-0001-model';
import type { FieldPath, TemplatePage } from '@generator/shared';

import { createInvoice, fromDocument, type SavedInvoice, toDocument } from '../invoice-data';
import { ItemsList } from '../items-list/items-list';
import { labels } from '../labels';

/** The form of Invoice / Libristo / 0001, with the amounts that the document will print. */
@Component({
  selector: 'gen-libristo-page',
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
  templateUrl: './libristo-page.html',
  styleUrl: './libristo-page.scss',
  providers: [
    { provide: MAT_FORM_FIELD_DEFAULT_OPTIONS, useValue: { appearance: 'outline', subscriptSizing: 'dynamic' } },
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class LibristoPage implements TemplatePage {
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

  protected readonly isInvoice = computed(() => this.invoice().settings.kind === 'invoice');
  protected readonly describeDate = describeDate;
  protected readonly formatDate = formatDate;

  protected readonly totals = computed(() => {
    const { extras, total, vatTotal } = this.review().amounts;
    return [
      ...extras.map(({ name, amount, sign }) => ({ label: name, value: `${amount} ${sign}` })),
      { label: 'Total without VAT', value: `${total.amount} ${total.sign}` },
      ...(this.isInvoice() ? [{ label: 'In the VAT summary', value: vatTotal }] : []),
    ];
  });

  /** Whether a number is wrong, so that the totals will still change. */
  protected readonly arePreliminary = computed(() => {
    const { items, shipping, discount, exchangeRate, vatCurrency } = this.form;
    const numbers = [...items].flatMap((item) => [item.quantity, item.price]);
    return [...numbers, shipping, discount, exchangeRate, vatCurrency].some((field) => field().invalid());
  });

  protected readonly missing = computed(() => {
    const { items, ...fields } = this.invoice();
    const important = [
      ...(this.isInvoice() ? (['invoiceNumber'] as const) : []),
      'orderNumber',
      'issueDate',
      ...(this.isInvoice() ? (['supplyDate'] as const) : []),
      'sellerName',
      'buyerName',
      'recipientName',
    ] as const;
    return [
      ...important.map((name) => ({
        label: labels[name],
        field: this.form[name],
        isEmpty: fields[name].trim() === '',
      })),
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
