import { ChangeDetectionStrategy, Component, computed, signal } from '@angular/core';
import { form, FormField, FormRoot, validateTree } from '@angular/forms/signals';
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
import { currencyCodes, reviewInvoice } from '@generator/invoice-alza-0001-model';
import type { FieldPath, TemplatePage } from '@generator/shared';

import { type EntryCell, EntryList } from '../entry-list/entry-list';
import {
  createErasureCode,
  createInvoice,
  createItem,
  createOffer,
  type ErasureCodeData,
  fromDocument,
  type ItemData,
  type OfferData,
  type SavedInvoice,
  toDocument,
} from '../invoice-data';
import { labels } from '../labels';

/** The form of Invoice / Alza / 0001, with the amounts that the invoice will print. */
@Component({
  selector: 'gen-alza-page',
  imports: [
    CurrencyField,
    EntryList,
    FormField,
    FormRoot,
    InputField,
    LogoField,
    MatFormField,
    MatHint,
    MatInput,
    MatLabel,
    OpenPoints,
    Totals,
  ],
  templateUrl: './alza-page.html',
  styleUrl: './alza-page.scss',
  providers: [
    { provide: MAT_FORM_FIELD_DEFAULT_OPTIONS, useValue: { appearance: 'outline', subscriptSizing: 'dynamic' } },
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class AlzaPage implements TemplatePage {
  private readonly invoice = signal(createInvoice(new Date()));

  /** Without the pictures, which have been checked when they were chosen and take too long for every key press. */
  private readonly review = computed(() =>
    reviewInvoice(toDocument({ ...this.invoice(), logo: '', advertLogo: '', stamp: '' })),
  );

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

  protected readonly itemCells = computed((): readonly EntryCell<ItemData>[] => [
    { key: 'description', label: labels['items[].description'], kind: 'lines', isWide: true, important: 'invoices' },
    { key: 'code', label: labels['items[].code'], hint: 'Such as “BT204”' },
    { key: 'quantity', label: labels['items[].quantity'], kind: 'number', hint: '1 if it is empty' },
    {
      key: 'unitPrice',
      label: labels['items[].unitPrice'],
      kind: 'number',
      unit: this.invoice().currency,
      hint: this.isCredit() ? 'Negative for what the customer gets back' : 'Negative for a discount',
    },
    { key: 'vatRate', label: labels['items[].vatRate'], kind: 'number', unit: '%', hint: '0 if it is empty' },
    { key: 'warranty', label: labels['items[].warranty'] },
  ]);

  protected readonly erasureCodeCells: readonly EntryCell<ErasureCodeData>[] = [
    { key: 'product', label: labels['erasureCodes[].product'] },
    { key: 'code', label: labels['erasureCodes[].code'] },
  ];

  protected readonly offerCells = computed((): readonly EntryCell<OfferData>[] => [
    { key: 'service', label: labels['offers[].service'], isWide: true },
    {
      key: 'product',
      label: labels['offers[].product'],
      isWide: true,
      hint: 'Prints above the service. Leave it empty for more services of the same product.',
    },
    { key: 'price', label: labels['offers[].price'], kind: 'number', unit: this.invoice().currency },
    { key: 'availableUntil', label: labels['offers[].availableUntil'], kind: 'date' },
  ]);

  protected readonly createItem = createItem;
  protected readonly createErasureCode = createErasureCode;
  protected readonly createOffer = createOffer;

  protected readonly totals = computed(() => {
    const { total, vatGroups, rounding, payable } = this.review().amounts;
    return [
      ...vatGroups.map(({ rate, vat }) => ({ label: `VAT ${rate}`, value: vat })),
      { label: 'Total with VAT', value: total },
      { label: 'Rounding', value: rounding },
      { label: 'To pay', value: `${payable} ${this.invoice().currency}` },
    ];
  });

  /** Whether a number is wrong, so that the totals will still change. */
  protected readonly arePreliminary = computed(() =>
    [...this.form.items].some((item) =>
      [item.quantity, item.unitPrice, item.vatRate].some((field) => field().invalid()),
    ),
  );

  protected readonly missing = computed(() => {
    const { documentNumber, originalInvoiceNumber, issueDate, dueDate, sellerName, customerName, items } =
      this.invoice();
    return [
      { label: labels.documentNumber, field: this.form.documentNumber, isEmpty: documentNumber.trim() === '' },
      {
        label: labels.originalInvoiceNumber,
        field: this.form.originalInvoiceNumber,
        isEmpty: this.isCredit() && originalInvoiceNumber.trim() === '',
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
