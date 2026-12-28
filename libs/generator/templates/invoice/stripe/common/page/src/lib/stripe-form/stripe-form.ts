import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { FormField, FormRoot } from '@angular/forms/signals';
import { MatCheckbox } from '@angular/material/checkbox';
import { MAT_FORM_FIELD_DEFAULT_OPTIONS } from '@angular/material/form-field';
import { MatFormField, MatHint, MatInput, MatLabel } from '@angular/material/input';
import {
  CurrencyField,
  describeDate,
  hasWrongNumber,
  InputField,
  isItemUsed,
  ItemsEditor,
  LogoField,
  OpenPoints,
  Totals,
} from '@generator/form';
import {
  type BankInstructions,
  currencyCodes,
  defaultAccentColor,
  type ReverseChargeNote,
  type Rounding,
} from '@generator/invoice-stripe-model';

import { EntriesEditor } from '../entries-editor/entries-editor';
import type { InvoiceEditor } from '../invoice-editor';
import { labels } from '../labels';

const roundingChoices: Readonly<Record<Rounding, { readonly label: string; readonly hint: string }>> = {
  'per-line': { label: 'Per line', hint: 'Each line and the tax are rounded, then added.' },
  'at-end': {
    label: 'At the end',
    hint: 'Calculates exactly and rounds only what is printed, so lines can differ from the total by a cent.',
  },
};

const bankChoices: Readonly<Record<BankInstructions, string>> = {
  'bank-transfer': 'Bank transfer, with amount and reference',
  ach: 'ACH, for a bank in the USA',
};

const reverseChargeNoteChoices: Readonly<Record<ReverseChargeNote, string>> = {
  items: 'Beside each item, with a note at the end',
  totals: 'As a line of the totals',
};

/** The form of every version of the Stripe invoice, with the amounts that the invoice will print. */
@Component({
  selector: 'gen-stripe-form',
  imports: [
    CurrencyField,
    EntriesEditor,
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
  templateUrl: './stripe-form.html',
  styleUrl: './stripe-form.scss',
  providers: [
    { provide: MAT_FORM_FIELD_DEFAULT_OPTIONS, useValue: { appearance: 'outline', subscriptSizing: 'dynamic' } },
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class StripeForm {
  readonly editor = input.required<InvoiceEditor>();
  readonly heading = input.required<string>();

  protected readonly form = computed(() => this.editor().form);
  protected readonly amounts = computed(() => this.editor().review().amounts);
  protected readonly dates = computed(() => this.editor().review().dates);
  protected readonly describeDate = describeDate;
  protected readonly isReceipt = computed(() => this.editor().invoice().settings.kind === 'receipt');
  /** What the form makes, for the warnings about empty fields. */
  protected readonly documents = computed(() => (this.isReceipt() ? 'receipts' : 'invoices'));

  protected readonly totals = computed(() => {
    const { totals, amountDue } = this.amounts();
    const label = this.isReceipt() ? 'Amount paid' : 'Amount due';
    return [...totals.map(({ name, value }) => ({ label: name, value })), { label, value: amountDue }];
  });

  /** Whether a number is wrong, so that the totals will still change. */
  protected readonly arePreliminary = computed(() => {
    const { items, discount, taxRate } = this.form();
    return hasWrongNumber(items) || discount().invalid() || taxRate().invalid();
  });

  protected readonly missing = computed(() => {
    const { invoiceNumber, dueDate, receiptNumber, paidDate, sellerName, clientName, items } = this.editor().invoice();
    const fields = this.form();
    const kindFields = this.isReceipt()
      ? [
          { label: labels.receiptNumber, field: fields.receiptNumber, isEmpty: receiptNumber.trim() === '' },
          { label: labels.paidDate, field: fields.paidDate, isEmpty: paidDate === '' },
        ]
      : [{ label: labels.dueDate, field: fields.dueDate, isEmpty: dueDate === '' }];
    return [
      { label: labels.invoiceNumber, field: fields.invoiceNumber, isEmpty: invoiceNumber.trim() === '' },
      ...kindFields,
      { label: labels.sellerName, field: fields.sellerName, isEmpty: sellerName.trim() === '' },
      { label: labels.clientName, field: fields.clientName, isEmpty: clientName.trim() === '' },
      { label: labels.items, field: fields.items, isEmpty: items.every((item) => !isItemUsed(item)) },
    ].filter(({ isEmpty }) => isEmpty);
  });

  protected readonly labels = labels;
  protected readonly itemLabels = {
    description: labels['items[].description'],
    unitCost: labels['items[].unitCost'],
    quantity: labels['items[].quantity'],
  };
  protected readonly colorHint = `Such as ${defaultAccentColor}, the grey-blue that it has if empty`;
  protected readonly currencyCodes = currencyCodes;
  protected readonly roundingChoices = Object.entries(roundingChoices);
  protected readonly roundingHint = computed(() => roundingChoices[this.editor().invoice().settings.rounding].hint);
  protected readonly reverseChargeNoteChoices = Object.entries(reverseChargeNoteChoices);
  protected readonly bankChoices = Object.entries(bankChoices);
}
