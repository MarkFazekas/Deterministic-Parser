import { ChangeDetectionStrategy, Component, computed, signal } from '@angular/core';
import { form, FormField, FormRoot, validateTree } from '@angular/forms/signals';
import { MAT_FORM_FIELD_DEFAULT_OPTIONS } from '@angular/material/form-field';
import { MatFormField, MatHint, MatInput, MatLabel } from '@angular/material/input';
import { type DateFormat, reviewInvoice, type Rounding } from '@generator/invoice-wise-web-0001-model';
import type { FieldPath, TemplatePage } from '@generator/shared';

import { CurrencyField } from '../currency-field/currency-field';
import { createInvoice, fromDocument, isItemUsed, type SavedInvoice, toDocument } from '../invoice-data';
import { InvoiceField } from '../invoice-field/invoice-field';
import { InvoiceTotals } from '../invoice-totals/invoice-totals';
import { ItemsEditor } from '../items-editor/items-editor';
import { labels } from '../labels';
import { LogoField } from '../logo-field/logo-field';
import { OpenPoints } from '../open-points/open-points';
import { findField, findPath } from './find-field';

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

/** The form of Invoice / Wise Web / 0001, with the amounts that the invoice will print. */
@Component({
  selector: 'gen-wise-web-page',
  imports: [
    CurrencyField,
    FormField,
    FormRoot,
    InvoiceField,
    InvoiceTotals,
    ItemsEditor,
    LogoField,
    MatFormField,
    MatHint,
    MatInput,
    MatLabel,
    OpenPoints,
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

  /** Row numbers of the items that are part of the document, in its order. */
  private readonly usedRows = computed(() =>
    this.invoice().items.flatMap((item, index) => (isItemUsed(item) ? index : [])),
  );

  protected readonly form = form(
    this.invoice,
    (path) => {
      validateTree(path, ({ fieldTree }) =>
        this.review().problems.map(({ path: problemPath, message }) => ({
          kind: 'invoice',
          message,
          fieldTree: findField(fieldTree, problemPath, this.usedRows()),
        })),
      );
    },
    { name: 'invoice' },
  );

  protected readonly amounts = computed(() => this.review().amounts);
  protected readonly dates = computed(() => this.review().dates);

  private readonly wrongRows = computed(() =>
    this.invoice().items.map((_, index) => {
      const item = this.form.items[index];
      return item !== undefined && (item.unitCost().invalid() || item.quantity().invalid());
    }),
  );

  /** Empty for an unused item and for one with a wrong number, whose amount nobody knows. */
  protected readonly itemAmounts = computed(() => {
    const printed = this.amounts().items;
    const usedRows = this.usedRows();
    return this.wrongRows().map((isWrong, index) => (isWrong ? '' : (printed[usedRows.indexOf(index)]?.amount ?? '')));
  });

  protected readonly hasWrongNumber = computed(
    () =>
      this.wrongRows().includes(true) ||
      [this.form.discount, this.form.taxRate, this.form.shipping].some((field) => field().invalid()),
  );

  protected readonly labels = labels;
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
