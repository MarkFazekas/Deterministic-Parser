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
  OpenPoints,
  placeProblems,
} from '@generator/form';
import {
  type AddressHeading,
  addressHeadings,
  reviewTransaction,
} from '@generator/invoice-transaction-details-0003-model';
import { currencyCodes } from '@generator/invoice-transaction-details-model';
import { AmountsFields, emptyPaymentAmounts, itemLabels } from '@generator/invoice-transaction-details-page';
import type { FieldPath, TemplatePage } from '@generator/shared';

import { labels } from '../labels';
import { createTransaction, fromDocument, type SavedTransaction, toDocument } from '../transaction-data';

/** The amounts outside the items that the sums depend on. */
const amountFields = Object.keys(emptyPaymentAmounts) as (keyof typeof emptyPaymentAmounts)[];

/** The texts that a document should have, in the order of the form. */
const importantFields = ['title', 'transactionId', 'shippingAddress', 'sellerName'] as const;

/** What the form says about each way to print the heading of the address. */
const headingNames: Readonly<Record<AddressHeading, string>> = {
  bold: 'Bold, with a line below',
  plain: 'Plain',
};

const headingChoices = addressHeadings.map((value) => ({ value, name: headingNames[value] }));

/** The form of Invoice / Transaction Details / 0003, with the amounts that the document will print. */
@Component({
  selector: 'gen-transaction-details-0003-page',
  imports: [
    AmountsFields,
    CurrencyField,
    FormField,
    FormRoot,
    InputField,
    ItemsEditor,
    MatFormField,
    MatHint,
    MatInput,
    MatLabel,
    OpenPoints,
  ],
  templateUrl: './transaction-details-page.html',
  styleUrl: './transaction-details-page.scss',
  providers: [
    { provide: MAT_FORM_FIELD_DEFAULT_OPTIONS, useValue: { appearance: 'outline', subscriptSizing: 'dynamic' } },
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class TransactionDetailsPage implements TemplatePage {
  private readonly transaction = signal(createTransaction(new Date()));
  private readonly review = computed(() => reviewTransaction(toDocument(this.transaction())));

  protected readonly form = form(
    this.transaction,
    (path) => {
      validateTree(path, ({ fieldTree }) =>
        placeProblems(fieldTree, this.review().problems, listUsedRows(this.transaction().items)),
      );
    },
    { name: 'transaction' },
  );

  protected readonly amounts = computed(() => this.review().amounts);
  protected readonly printedDate = computed(() => this.review().transactionDate);
  protected readonly describeDate = describeDate;

  /** Whether a number is wrong, so that the sums will still change. */
  protected readonly arePreliminary = computed(
    () => hasWrongNumber(this.form.items) || amountFields.some((field) => this.form[field]().invalid()),
  );

  protected readonly missing = computed(() => {
    const data = this.transaction();
    return [
      ...importantFields.map((name) => ({
        label: labels[name],
        field: this.form[name],
        isEmpty: data[name].trim() === '',
      })),
      { label: labels.items, field: this.form.items, isEmpty: data.items.every((item) => !isItemUsed(item)) },
    ].filter(({ isEmpty }) => isEmpty);
  });

  protected readonly labels = labels;
  protected readonly itemLabels = itemLabels;
  protected readonly currencyCodes = currencyCodes;
  protected readonly headingChoices = headingChoices;

  /** Lists the wrong values, also an unfinished date, which the data does not show. */
  listErrors(): readonly FieldPath[] {
    return listErrors(this.form);
  }

  /** Leads to the first wrong value. */
  focusFirstError(): void {
    focusFirstError(this.form);
  }

  /** Writes the input document as filled in. */
  toDocument(): unknown {
    return toDocument(this.transaction());
  }

  /** Fills in every field from an input document. */
  loadDocument(document: unknown): void {
    this.transaction.set(fromDocument(document as SavedTransaction)); // The shell has checked it.
  }
}
