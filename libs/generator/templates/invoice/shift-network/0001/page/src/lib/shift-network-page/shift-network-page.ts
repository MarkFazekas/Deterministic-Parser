import { ChangeDetectionStrategy, Component, computed, signal } from '@angular/core';
import { form, FormField, FormRoot, validateTree } from '@angular/forms/signals';
import { MAT_FORM_FIELD_DEFAULT_OPTIONS } from '@angular/material/form-field';
import { MatFormField, MatHint, MatInput, MatLabel } from '@angular/material/input';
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
import { currencyCodes, reviewInvoice, type Rounding } from '@generator/invoice-shift-network-0001-model';
import type { FieldPath, TemplatePage } from '@generator/shared';

import { createInvoice, fromDocument, type SavedInvoice, toDocument } from '../invoice-data';
import { labels } from '../labels';
import { PaymentsEditor } from '../payments-editor/payments-editor';

const roundingChoices: Readonly<Record<Rounding, { readonly label: string; readonly hint: string }>> = {
  'per-line': { label: 'Per line', hint: 'Each line is rounded, then added.' },
  'at-end': {
    label: 'At the end',
    hint: 'Adds the exact amounts and rounds the sum, so lines can differ from it by a cent.',
  },
};

/** The form of Invoice / Shift Network / 0001, with the amounts that the invoice will print. */
@Component({
  selector: 'gen-shift-network-page',
  imports: [
    CurrencyField,
    FormField,
    FormRoot,
    InputField,
    ItemsEditor,
    LogoField,
    MatFormField,
    MatHint,
    MatInput,
    MatLabel,
    OpenPoints,
    PaymentsEditor,
    Totals,
  ],
  templateUrl: './shift-network-page.html',
  styleUrl: './shift-network-page.scss',
  providers: [
    { provide: MAT_FORM_FIELD_DEFAULT_OPTIONS, useValue: { appearance: 'outline', subscriptSizing: 'dynamic' } },
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ShiftNetworkPage implements TemplatePage {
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
    const { purchases, paid, outstanding } = this.amounts();
    return [
      { label: 'Total purchases', value: purchases },
      { label: 'Total payments', value: paid },
      { label: 'Balance due', value: outstanding },
    ];
  });

  /** Whether a number is wrong, so that the totals will still change. */
  protected readonly arePreliminary = computed(
    () => hasWrongNumber(this.form.items) || [...this.form.payments].some((payment) => payment.amount().invalid()),
  );

  protected readonly missing = computed(() => {
    const { invoiceNumber, dueDate, sellerName, clientName, items } = this.invoice();
    return [
      { label: labels.invoiceNumber, field: this.form.invoiceNumber, isEmpty: invoiceNumber.trim() === '' },
      { label: labels.dueDate, field: this.form.dueDate, isEmpty: dueDate === '' },
      { label: labels.sellerName, field: this.form.sellerName, isEmpty: sellerName.trim() === '' },
      { label: labels.clientName, field: this.form.clientName, isEmpty: clientName.trim() === '' },
      { label: labels.items, field: this.form.items, isEmpty: items.every((item) => !isItemUsed(item)) },
    ].filter(({ isEmpty }) => isEmpty);
  });

  protected readonly labels = labels;
  protected readonly itemLabels = {
    productNumber: labels['items[].productNumber'],
    description: labels['items[].description'],
    unitCost: labels['items[].unitCost'],
    quantity: labels['items[].quantity'],
  };
  protected readonly currencyCodes = currencyCodes;
  protected readonly roundingChoices = Object.entries(roundingChoices);
  protected readonly roundingHint = computed(() => roundingChoices[this.invoice().settings.rounding].hint);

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
