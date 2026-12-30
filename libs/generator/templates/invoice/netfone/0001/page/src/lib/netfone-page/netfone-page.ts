import { ChangeDetectionStrategy, Component, computed, signal } from '@angular/core';
import { form, FormField, FormRoot, validateTree } from '@angular/forms/signals';
import { MatCheckbox } from '@angular/material/checkbox';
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
import { currencyCodes, formatDate, reviewInvoice } from '@generator/invoice-netfone-0001-model';
import type { FieldPath, TemplatePage } from '@generator/shared';

import { createInvoice, fromDocument, type SavedInvoice, toDocument } from '../invoice-data';
import { labels } from '../labels';
import { SectionsList } from '../sections-list/sections-list';

/** The form of Invoice / Netfone / 0001, with the amounts that the invoice will print. */
@Component({
  selector: 'gen-netfone-page',
  imports: [CurrencyField, FormField, FormRoot, InputField, LogoField, MatCheckbox, OpenPoints, SectionsList, Totals],
  templateUrl: './netfone-page.html',
  styleUrl: './netfone-page.scss',
  providers: [
    { provide: MAT_FORM_FIELD_DEFAULT_OPTIONS, useValue: { appearance: 'outline', subscriptSizing: 'dynamic' } },
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class NetfonePage implements TemplatePage {
  private readonly invoice = signal(createInvoice(new Date()));

  private readonly review = computed(() => reviewInvoice(toDocument(this.invoice())));

  protected readonly form = form(
    this.invoice,
    (path) => {
      validateTree(path, ({ fieldTree }) => placeProblems(fieldTree, this.review().problems));
    },
    { name: 'invoice' },
  );

  protected readonly totals = computed(() => {
    const { rounding, vatGroups, total, totalInWords, payable, sign } = this.review().amounts;
    return [
      ...(rounding === '' ? [] : [{ label: 'Rounding difference', value: `${rounding} ${sign}` }]),
      { label: 'Net', value: `${total.net} ${sign}` },
      ...vatGroups.map(({ rate, vat }) => ({ label: `VAT ${rate}%`, value: `${vat} ${sign}` })),
      { label: 'Total', value: `${total.gross} ${sign}` },
      { label: 'In words', value: totalInWords },
      { label: 'To be paid', value: `${payable} ${sign}` },
    ];
  });

  /** Whether a number is wrong, so that the totals will still change. */
  protected readonly arePreliminary = computed(() =>
    [...this.form.sections]
      .flatMap(({ items }) => [...items])
      .some((item) => [item.quantity, item.duration, item.unitCost, item.vatRate].some((field) => field().invalid())),
  );

  protected readonly missing = computed(() => {
    const { invoiceNumber, issueDate, dueDate, sellerName, customerName, sections } = this.invoice();
    return [
      { label: labels.invoiceNumber, field: this.form.invoiceNumber, isEmpty: invoiceNumber.trim() === '' },
      { label: labels.issueDate, field: this.form.issueDate, isEmpty: issueDate === '' },
      { label: labels.dueDate, field: this.form.dueDate, isEmpty: dueDate === '' },
      { label: labels.sellerName, field: this.form.sellerName, isEmpty: sellerName.trim() === '' },
      { label: labels.customerName, field: this.form.customerName, isEmpty: customerName.trim() === '' },
      {
        label: labels['sections[].items'],
        field: this.form.sections,
        isEmpty: sections.flatMap(({ items }) => items).every(({ description }) => description.trim() === ''),
      },
    ].filter(({ isEmpty }) => isEmpty);
  });

  protected readonly labels = labels;
  protected readonly currencyCodes = currencyCodes;

  /** Says how a date prints. */
  protected describe(isoDate: string): string {
    return describeDate(isoDate, formatDate(isoDate));
  }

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
