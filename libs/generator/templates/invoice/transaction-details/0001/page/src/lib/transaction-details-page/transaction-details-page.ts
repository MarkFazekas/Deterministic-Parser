import { ChangeDetectionStrategy, Component, computed, signal } from '@angular/core';
import { form, FormField, FormRoot, validateTree } from '@angular/forms/signals';
import { MatCheckbox } from '@angular/material/checkbox';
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
  Totals,
} from '@generator/form';
import {
  currencyCodes,
  pageNames,
  type PurchaseTotal,
  reviewTransaction,
} from '@generator/invoice-transaction-details-0001-model';
import type { FieldPath, TemplatePage } from '@generator/shared';

import { ActivitiesEditor } from '../activities-editor/activities-editor';
import { labels } from '../labels';
import { createTransaction, fromDocument, type SavedTransaction, toDocument } from '../transaction-data';

const purchaseTotalChoices: Readonly<Record<PurchaseTotal, { readonly label: string; readonly hint: string }>> = {
  negative: { label: 'With a minus', hint: 'As in most originals, such as -$1 249,50 USD.' },
  plain: { label: 'Without a minus', hint: 'As in some originals, also without a space, such as $1249,50 USD.' },
  hidden: { label: 'Not printed', hint: 'As in repeated payments. The sum below the items is still printed.' },
};

/** The amounts outside the lists that the sums depend on. */
const amountFields = ['amount', 'salesTax', 'shipping', 'handling', 'insurance', 'discount', 'fee'] as const;

/** The texts that a document should have, in the order of the form. */
const importantFields = ['title', 'transactionId', 'billingAddress', 'sellerName'] as const;

/** The form of Invoice / Transaction Details / 0001, with the amounts that the document will print. */
@Component({
  selector: 'gen-transaction-details-page',
  imports: [
    ActivitiesEditor,
    CurrencyField,
    FormField,
    FormRoot,
    InputField,
    ItemsEditor,
    MatCheckbox,
    MatFormField,
    MatHint,
    MatInput,
    MatLabel,
    OpenPoints,
    Totals,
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
  protected readonly dates = computed(() => this.review().dates);
  protected readonly describeDate = describeDate;
  protected readonly totals = computed(() => this.amounts().rows.map(({ name, value }) => ({ label: name, value })));

  /** Whether a number is wrong, so that the sums will still change. */
  protected readonly arePreliminary = computed(
    () => hasWrongNumber(this.form.items) || amountFields.some((field) => this.form[field]().invalid()),
  );

  protected readonly missing = computed(() => {
    const data = this.transaction();
    const hasNothingPaid = data.amount.trim() === '' && data.items.every((item) => !isItemUsed(item));
    return [
      ...importantFields.map((name) => ({
        label: labels[name],
        field: this.form[name],
        isEmpty: data[name].trim() === '',
      })),
      { label: labels.items, field: this.form.items, isEmpty: hasNothingPaid },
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
  protected readonly pageNames = pageNames;
  protected readonly purchaseTotalChoices = Object.entries(purchaseTotalChoices);
  protected readonly purchaseTotalHint = computed(
    () => purchaseTotalChoices[this.transaction().settings.purchaseTotal].hint,
  );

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
