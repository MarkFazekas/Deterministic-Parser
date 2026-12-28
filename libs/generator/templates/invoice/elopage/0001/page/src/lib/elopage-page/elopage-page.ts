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
import { currencyCodes, type DateFormat, type Language, reviewInvoice } from '@generator/invoice-elopage-0001-model';
import type { FieldPath, TemplatePage } from '@generator/shared';

import { createInvoice, fromDocument, type InvoiceKind, type SavedInvoice, toDocument } from '../invoice-data';
import { ItemsList } from '../items-list/items-list';
import { labels } from '../labels';

const kindChoices: Readonly<Record<InvoiceKind, string>> = {
  invoice: 'Invoice',
  cancellation: 'Cancellation of an invoice',
};

const languageChoices: Readonly<Record<Language, string>> = { en: 'English', de: 'German' };

const dateFormatChoices: Readonly<Record<DateFormat, string>> = {
  'D. MMMM YYYY': 'D. MMMM YYYY, as in English originals',
  'DD.MM.YYYY': 'DD.MM.YYYY, as in German originals',
};

/** The form of Invoice / elopage / 0001, with the amounts that the invoice will print. */
@Component({
  selector: 'gen-elopage-page',
  imports: [
    CurrencyField,
    FormField,
    FormRoot,
    InputField,
    ItemsList,
    LogoField,
    MatCheckbox,
    MatFormField,
    MatHint,
    MatInput,
    MatLabel,
    OpenPoints,
    Totals,
  ],
  templateUrl: './elopage-page.html',
  styleUrl: './elopage-page.scss',
  providers: [
    { provide: MAT_FORM_FIELD_DEFAULT_OPTIONS, useValue: { appearance: 'outline', subscriptSizing: 'dynamic' } },
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ElopagePage implements TemplatePage {
  private readonly invoice = signal(createInvoice(new Date()));

  /** Without the images, which have been checked when they were chosen and take too long for every key press. */
  private readonly review = computed(() =>
    reviewInvoice(toDocument({ ...this.invoice(), logo: '', resellerLogo: '' })),
  );

  protected readonly form = form(
    this.invoice,
    (path) => {
      validateTree(path, ({ fieldTree }) => placeProblems(fieldTree, this.review().problems));
    },
    { name: 'invoice' },
  );

  protected readonly amounts = computed(() => this.review().amounts);
  protected readonly dates = computed(() => this.review().dates);
  protected readonly describeDate = describeDate;

  protected readonly totals = computed(() => {
    const { net, taxRate, tax, total } = this.amounts();
    return [
      { label: 'Net', value: net },
      { label: `VAT (${taxRate})`, value: tax },
      { label: 'Total', value: total },
    ];
  });

  /** Whether a number is wrong, so that the totals will still change. */
  protected readonly arePreliminary = computed(
    () =>
      this.form.taxRate().invalid() ||
      Array.from(this.form.items, (item) => [item.unitCost, item.quantity, item.discount])
        .flat()
        .some((field) => field().invalid()),
  );

  protected readonly missing = computed(() => {
    const { invoiceNumber, sellerName, customerName, items } = this.invoice();
    return [
      { label: labels.invoiceNumber, field: this.form.invoiceNumber, isEmpty: invoiceNumber.trim() === '' },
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
  protected readonly kindChoices = Object.entries(kindChoices);
  protected readonly languageChoices = Object.entries(languageChoices);
  protected readonly dateFormatChoices = Object.entries(dateFormatChoices);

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
