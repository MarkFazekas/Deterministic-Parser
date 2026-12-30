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
import { currencyCodes, reviewInvoice } from '@generator/invoice-dhl-duty-0001-model';
import type { FieldPath, TemplatePage } from '@generator/shared';

import { createInvoice, fromDocument, type SavedInvoice, toDocument } from '../invoice-data';
import { ItemsList } from '../items-list/items-list';
import { labels } from '../labels';

/** The form of Invoice / Dhl Duty / 0001, with the amounts that the invoice will print. */
@Component({
  selector: 'gen-dhl-duty-page',
  imports: [CurrencyField, FormRoot, InputField, ItemsList, LogoField, OpenPoints, Totals],
  templateUrl: './dhl-duty-page.html',
  styleUrl: './dhl-duty-page.scss',
  providers: [
    { provide: MAT_FORM_FIELD_DEFAULT_OPTIONS, useValue: { appearance: 'outline', subscriptSizing: 'dynamic' } },
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class DhlDutyPage implements TemplatePage {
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
    const { total, publicCharges, payable } = this.review().amounts;
    return [
      { label: 'Net total of the invoice', value: total.net },
      { label: 'VAT of the invoice', value: total.vat },
      { label: 'Gross total of the invoice', value: total.gross },
      { label: 'Public charges', value: publicCharges },
      { label: `Amount payable, ${this.invoice().currency}`, value: payable },
    ];
  });

  /** Whether a number is wrong, so that the totals will still change. */
  protected readonly arePreliminary = computed(() =>
    [
      this.form.customsDuty,
      this.form.importVat,
      ...[...this.form.items].flatMap((item) => [item.quantity, item.unitCost, item.vatRate]),
    ].some((field) => field().invalid()),
  );

  protected readonly missing = computed(() => {
    const { items, ...fields } = this.invoice();
    const important = [
      'invoiceNumber',
      'waybillNumber',
      'issueDate',
      'dueDate',
      'sellerName',
      'consigneeName',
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
