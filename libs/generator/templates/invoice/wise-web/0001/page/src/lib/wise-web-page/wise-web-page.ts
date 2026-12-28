import { ChangeDetectionStrategy, Component, computed, signal } from '@angular/core';
import { form, FormField, FormRoot, validateTree } from '@angular/forms/signals';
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
import { currencyCodes, type DateFormat, reviewInvoice, type Rounding } from '@generator/invoice-wise-web-0001-model';
import type { FieldPath, TemplatePage } from '@generator/shared';

import { createInvoice, fromDocument, type SavedInvoice, toDocument } from '../invoice-data';
import { labels } from '../labels';

const roundingChoices: Readonly<Record<Rounding, { readonly label: string; readonly hint: string }>> = {
  'match-wise': {
    label: 'Match Wise',
    hint: 'Line amounts keep all decimals, whole totals have none, and only the totals are rounded.',
  },
  'per-line': { label: 'Per line', hint: 'Each line and the tax are rounded, then added.' },
  'at-end': {
    label: 'At the end',
    hint: 'Calculates exactly and rounds only what is printed, so lines can differ from the total by a cent.',
  },
};

const dateFormatChoices: Readonly<Record<DateFormat, string>> = {
  'DD/MM/YYYY': 'DD/MM/YYYY, as Wise',
  'YYYY-MM-DD': 'YYYY-MM-DD',
  'DD MMM YYYY': 'DD MMM YYYY, clear in every country',
};

/** The texts that nearly every invoice needs. */
const importantTexts = ['invoiceNumber', 'companyDetails', 'billTo', 'bankDetails'] as const;

/** The form of Invoice / Wise Web / 0001, with the amounts that the invoice will print. */
@Component({
  selector: 'gen-wise-web-page',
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
    Totals,
  ],
  templateUrl: './wise-web-page.html',
  styleUrl: './wise-web-page.scss',
  providers: [
    { provide: MAT_FORM_FIELD_DEFAULT_OPTIONS, useValue: { appearance: 'outline', subscriptSizing: 'dynamic' } },
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class WiseWebPage implements TemplatePage {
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

  /** Only two valid dates are printed, and ISO dates sort by day. A year below 1000 is still being typed. */
  protected readonly isDueTooEarly = computed(() => {
    const { issueDate, dueDate } = this.invoice();
    const arePrinted = this.dates().issueDate !== '' && this.dates().dueDate !== '';
    return arePrinted && issueDate >= '1000' && dueDate >= '1000' && dueDate < issueDate;
  });

  protected readonly totals = computed(() => {
    const { subtotal, discount, taxRate, tax, shipping, total } = this.amounts();
    return [
      { label: 'Subtotal', value: subtotal },
      ...(discount === '' ? [] : [{ label: 'Discount', value: discount }]),
      { label: `Tax (${taxRate})`, value: tax },
      { label: 'Shipping', value: shipping },
      { label: 'Invoice total', value: total },
    ];
  });

  /** Whether a number is wrong, so that the totals will still change. */
  protected readonly arePreliminary = computed(
    () =>
      hasWrongNumber(this.form.items) ||
      [this.form.discount, this.form.taxRate, this.form.shipping].some((field) => field().invalid()),
  );

  protected readonly missing = computed(() => {
    const invoice = this.invoice();
    const texts = importantTexts
      .filter((key) => invoice[key].trim() === '')
      .map((key) => ({ label: labels[key], field: this.form[key] }));
    const hasItems = invoice.items.some((item) => isItemUsed(item));
    return hasItems ? texts : [...texts, { label: labels.items, field: this.form.items }];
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
