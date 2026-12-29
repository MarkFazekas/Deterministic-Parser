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
import { currencyCodes, reviewInvoice } from '@generator/invoice-nav-online-0001-model';
import type { FieldPath, TemplatePage } from '@generator/shared';

import { createInvoice, fromDocument, type SavedInvoice, toDocument } from '../invoice-data';
import { ItemsList } from '../items-list/items-list';
import { labels } from '../labels';

/** The form of Invoice / Nav Online / 0001, with the amounts that the invoice will print. */
@Component({
  selector: 'gen-nav-online-page',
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
  templateUrl: './nav-online-page.html',
  styleUrl: './nav-online-page.scss',
  providers: [
    { provide: MAT_FORM_FIELD_DEFAULT_OPTIONS, useValue: { appearance: 'outline', subscriptSizing: 'dynamic' } },
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class NavOnlinePage implements TemplatePage {
  private readonly invoice = signal(createInvoice(new Date()));

  /** Without the logo, which has been checked when it was chosen and takes too long for every key press. */
  private readonly review = computed(() => reviewInvoice(toDocument({ ...this.invoice(), serviceLogo: '' })));

  protected readonly form = form(
    this.invoice,
    (path) => {
      validateTree(path, ({ fieldTree }) => placeProblems(fieldTree, this.review().problems));
    },
    { name: 'invoice' },
  );

  protected readonly dates = computed(() => this.review().dates);
  protected readonly describeDate = describeDate;

  protected readonly isCredit = computed(() => this.invoice().settings.kind === 'credit-note');

  protected readonly totals = computed(() => {
    const { net, vatGroups, vat, gross } = this.review().amounts;
    return [
      { label: 'Net value', value: net },
      ...vatGroups.map((group) => ({ label: `VAT ${group.rate}`, value: group.vat })),
      { label: 'VAT in total', value: vat },
      { label: 'Amount payable', value: gross },
    ];
  });

  /** Whether a number is wrong, so that the totals will still change. */
  protected readonly arePreliminary = computed(() =>
    [...this.form.items].some((item) =>
      [item.quantity, item.unitCost, item.vatRate].some((field) => field().invalid()),
    ),
  );

  protected readonly missing = computed(() => {
    const { documentNumber, referenceNumber, issueDate, dueDate, sellerName, customerName, items } = this.invoice();
    return [
      { label: labels.documentNumber, field: this.form.documentNumber, isEmpty: documentNumber.trim() === '' },
      {
        label: labels.referenceNumber,
        field: this.form.referenceNumber,
        isEmpty: this.isCredit() && referenceNumber.trim() === '',
      },
      { label: labels.issueDate, field: this.form.issueDate, isEmpty: issueDate === '' },
      { label: labels.dueDate, field: this.form.dueDate, isEmpty: dueDate === '' },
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
