import { ChangeDetectionStrategy, Component, computed, signal } from '@angular/core';
import { form, FormField, FormRoot, validateTree } from '@angular/forms/signals';
import { MatCheckbox } from '@angular/material/checkbox';
import { MAT_FORM_FIELD_DEFAULT_OPTIONS } from '@angular/material/form-field';
import { MatFormField, MatHint, MatInput, MatLabel } from '@angular/material/input';
import {
  CurrencyField,
  describeDate,
  findPath,
  hasWrongNumber,
  InputField,
  isItemUsed,
  ItemsEditor,
  listUsedRows,
  LogoField,
  OpenPoints,
  placeProblems,
  Totals,
} from '@generator/form';
import {
  currencyCodes,
  type DateFormat,
  reviewInvoice,
  type Rounding,
} from '@generator/invoice-wise-classic-0001-model';
import type { FieldPath, TemplatePage } from '@generator/shared';

import { createInvoice, fromDocument, type SavedInvoice, toDocument } from '../invoice-data';
import { labels } from '../labels';

const roundingChoices: Readonly<Record<Rounding, { readonly label: string; readonly hint: string }>> = {
  'per-line': { label: 'Per line', hint: 'Each line and the tax are rounded, then added.' },
  'at-end': {
    label: 'At the end',
    hint: 'Calculates exactly and rounds only what is printed, so lines can differ from the total by a cent.',
  },
};

const dateFormatChoices: Readonly<Record<DateFormat, string>> = {
  'MM/DD/YYYY': 'MM/DD/YYYY, as Wise',
  'YYYY-MM-DD': 'YYYY-MM-DD',
  'DD MMM YYYY': 'DD MMM YYYY, clear in every country',
};

/** Where the customer pays to; one of them is enough. */
const bankFields = [
  'accountHolder',
  'accountNumber',
  'abaRoutingNumber',
  'wireRoutingNumber',
  'otherBankDetails',
] as const;

/** The form of Invoice / Wise Classic / 0001, with the amounts that the invoice will print. */
@Component({
  selector: 'gen-wise-classic-page',
  imports: [
    CurrencyField,
    FormField,
    FormRoot,
    InputField,
    ItemsEditor,
    LogoField,
    MatCheckbox,
    MatFormField,
    MatHint,
    MatInput,
    MatLabel,
    OpenPoints,
    Totals,
  ],
  templateUrl: './wise-classic-page.html',
  styleUrl: './wise-classic-page.scss',
  providers: [
    { provide: MAT_FORM_FIELD_DEFAULT_OPTIONS, useValue: { appearance: 'outline', subscriptSizing: 'dynamic' } },
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class WiseClassicPage implements TemplatePage {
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
  protected readonly printedDate = computed(() => this.review().issueDate);
  protected readonly describeDate = describeDate;

  protected readonly totals = computed(() => {
    const { subtotal, discount, taxRate, tax, total } = this.amounts();
    return [
      { label: 'Subtotal', value: subtotal },
      ...(discount === '' ? [] : [{ label: 'Discount', value: discount }]),
      { label: `Tax (${taxRate})`, value: tax },
      { label: 'Invoice total', value: total },
    ];
  });

  /** Whether a number is wrong, so that the totals will still change. */
  protected readonly arePreliminary = computed(
    () => hasWrongNumber(this.form.items) || this.form.discount().invalid() || this.form.taxRate().invalid(),
  );

  protected readonly isBankMissing = computed(() => bankFields.every((key) => this.invoice()[key].trim() === ''));

  protected readonly missing = computed(() => {
    const { invoiceNumber, sellerName, clientName, items } = this.invoice();
    return [
      { label: labels.invoiceNumber, field: this.form.invoiceNumber, isEmpty: invoiceNumber.trim() === '' },
      { label: labels.sellerName, field: this.form.sellerName, isEmpty: sellerName.trim() === '' },
      { label: labels.clientName, field: this.form.clientName, isEmpty: clientName.trim() === '' },
      { label: labels.items, field: this.form.items, isEmpty: items.every((item) => !isItemUsed(item)) },
      { label: 'Bank account details', field: this.form.accountNumber, isEmpty: this.isBankMissing() },
    ].filter(({ isEmpty }) => isEmpty);
  });

  protected readonly labels = labels;
  protected readonly itemLabels = {
    description: labels['items[].description'],
    unitCost: labels['items[].unitCost'],
    quantity: labels['items[].quantity'],
  };
  protected readonly currencyCodes = currencyCodes;
  protected readonly roundingChoices = Object.entries(roundingChoices);
  protected readonly roundingHint = computed(() => roundingChoices[this.invoice().settings.rounding].hint);
  protected readonly dateFormatChoices = Object.entries(dateFormatChoices);

  /** Lists the wrong values, also an unfinished date, which the data does not show. */
  listErrors(): readonly FieldPath[] {
    return this.form()
      .errorSummary()
      .map(({ fieldTree }) => findPath(fieldTree));
  }

  /** Leads to the first wrong value. */
  focusFirstError(): void {
    this.form().errorSummary()[0]?.fieldTree().focusBoundControl();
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
