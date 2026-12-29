import { ChangeDetectionStrategy, Component, computed, signal } from '@angular/core';
import { form, FormField, FormRoot, validateTree } from '@angular/forms/signals';
import { MatCheckbox } from '@angular/material/checkbox';
import { MAT_FORM_FIELD_DEFAULT_OPTIONS } from '@angular/material/form-field';
import { MatFormField, MatHint, MatInput, MatLabel } from '@angular/material/input';
import { CurrencyField, focusFirstError, InputField, listErrors, placeProblems } from '@generator/form';
import { reviewInvoice } from '@generator/invoice-billingo-0001-model';
import { currencyCodes } from '@generator/invoice-billingo-model';
import { DatesFields, InvoiceSections } from '@generator/invoice-billingo-page';
import type { FieldPath, TemplatePage } from '@generator/shared';

import { createInvoice, fromDocument, type SavedInvoice, toDocument } from '../invoice-data';
import { labels } from '../labels';

/** The form of Invoice / Billingo / 0001, with the amounts that the invoice will print. */
@Component({
  selector: 'gen-billingo-0001-page',
  imports: [
    CurrencyField,
    DatesFields,
    FormField,
    FormRoot,
    InputField,
    InvoiceSections,
    MatCheckbox,
    MatFormField,
    MatHint,
    MatInput,
    MatLabel,
  ],
  templateUrl: './billingo-page.html',
  styleUrl: './billingo-page.scss',
  providers: [
    { provide: MAT_FORM_FIELD_DEFAULT_OPTIONS, useValue: { appearance: 'outline', subscriptSizing: 'dynamic' } },
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class BillingoPage implements TemplatePage {
  private readonly invoice = signal(createInvoice(new Date()));

  /** Without the logos, which have been checked when they were chosen and take too long for every key press. */
  protected readonly review = computed(() =>
    reviewInvoice(toDocument({ ...this.invoice(), logo: '', serviceLogo: '' })),
  );

  protected readonly form = form(
    this.invoice,
    (path) => {
      validateTree(path, ({ fieldTree }) => placeProblems(fieldTree, this.review().problems));
    },
    { name: 'invoice' },
  );

  protected readonly isCorrection = computed(() => this.invoice().settings.kind === 'corrective-invoice');
  protected readonly isReferenceMissing = computed(
    () => this.isCorrection() && this.invoice().referenceNumber.trim() === '',
  );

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
