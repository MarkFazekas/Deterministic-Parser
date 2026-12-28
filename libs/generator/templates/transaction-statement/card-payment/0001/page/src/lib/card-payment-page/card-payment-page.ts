import { ChangeDetectionStrategy, Component, computed, signal } from '@angular/core';
import { form, FormRoot, validateTree } from '@angular/forms/signals';
import { MAT_FORM_FIELD_DEFAULT_OPTIONS } from '@angular/material/form-field';
import {
  CurrencyField,
  describeDate,
  findPath,
  InputField,
  LogoField,
  OpenPoints,
  placeProblems,
} from '@generator/form';
import type { FieldPath, TemplatePage } from '@generator/shared';
import { currencyCodes, reviewStatement } from '@generator/transaction-statement-card-payment-0001-model';

import { ContactsEditor } from '../contacts-editor/contacts-editor';
import { labels } from '../labels';
import { createStatement, fromDocument, type SavedStatement, toDocument } from '../statement-data';

/** The form of Transaction Statement / Card Payment / 0001. */
@Component({
  selector: 'gen-card-payment-page',
  imports: [ContactsEditor, CurrencyField, FormRoot, InputField, LogoField, OpenPoints],
  templateUrl: './card-payment-page.html',
  styleUrl: './card-payment-page.scss',
  providers: [
    { provide: MAT_FORM_FIELD_DEFAULT_OPTIONS, useValue: { appearance: 'outline', subscriptSizing: 'dynamic' } },
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CardPaymentPage implements TemplatePage {
  private readonly statement = signal(createStatement(new Date()));

  /** Without the images, which have been checked when they were chosen and take too long for every key press. */
  private readonly review = computed(() => reviewStatement(toDocument({ ...this.statement(), logo: '', qrImage: '' })));

  protected readonly form = form(
    this.statement,
    (path) => {
      validateTree(path, ({ fieldTree }) =>
        placeProblems(fieldTree, this.review().problems, [...this.statement().contacts.keys()]),
      );
    },
    { name: 'statement' },
  );

  protected readonly printed = computed(() => this.review().printed);
  protected readonly describeDate = describeDate;

  /** Only two valid dates are printed, and ISO dates sort by day. */
  protected readonly isPaidLater = computed(() => {
    const { generatedDate, valueDate } = this.statement();
    return this.printed().generatedDate !== '' && this.printed().valueDate !== '' && valueDate > generatedDate;
  });

  /** One of them is enough to know the account. */
  protected readonly isAccountMissing = computed(() => {
    const { iban, accountNumber } = this.statement();
    return iban.trim() === '' && accountNumber.trim() === '';
  });

  /** The empty fields without which there is no statement. */
  protected readonly required = computed(() =>
    (['bankName', 'generatedDate', 'valueDate', 'amount'] as const)
      .filter((key) => this.statement()[key].trim() === '')
      .map((key) => ({ label: labels[key], field: this.form[key] })),
  );

  protected readonly missing = computed(() => {
    const { accountHolder, merchant } = this.statement();
    return [
      { label: labels.accountHolder, field: this.form.accountHolder, isEmpty: accountHolder.trim() === '' },
      { label: 'IBAN or account number', field: this.form.iban, isEmpty: this.isAccountMissing() },
      { label: labels.merchant, field: this.form.merchant, isEmpty: merchant.trim() === '' },
    ].filter(({ isEmpty }) => isEmpty);
  });

  protected readonly labels = labels;
  protected readonly currencyCodes = currencyCodes;

  /** Lists the wrong values and the empty required ones, also an unfinished date, which the data does not show. */
  listErrors(): readonly FieldPath[] {
    return this.form()
      .errorSummary()
      .map(({ fieldTree }) => findPath(fieldTree));
  }

  /** Leads to the first wrong value. */
  focusFirstError(): void {
    this.form().errorSummary()[0]?.fieldTree().focusBoundControl();
  }

  /** Writes the input document of the statement as filled in. */
  toDocument(): unknown {
    return toDocument(this.statement());
  }

  /** Fills in every field from an input document. */
  loadDocument(document: unknown): void {
    this.statement.set(fromDocument(document as SavedStatement)); // The shell has checked it.
  }
}
