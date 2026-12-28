import { computed, signal } from '@angular/core';
import { form, validateTree } from '@angular/forms/signals';
import { focusFirstError, listErrors, listUsedRows, placeProblems } from '@generator/form';
import { makeReview } from '@generator/invoice-stripe-model';
import type { FieldPath, TemplateId, TemplatePage } from '@generator/shared';

import { createInvoice, fromDocument, type SavedInvoice, toDocument } from './invoice-data';

/** The state of the form, for the page of each version. The form that shows it is `StripeForm`. */
export class InvoiceEditor implements TemplatePage {
  /** The fields as typed. */
  readonly invoice = signal(createInvoice(new Date()));

  private readonly reviewInvoice: ReturnType<typeof makeReview>;

  /** Without the logo, which has been checked when it was chosen and takes too long for every key press. */
  readonly review = computed(() => this.reviewInvoice(toDocument(this.templateId, { ...this.invoice(), logo: '' })));

  readonly form = form(
    this.invoice,
    (path) => {
      validateTree(path, ({ fieldTree }) =>
        placeProblems(fieldTree, this.review().problems, listUsedRows(this.invoice().items)),
      );
    },
    { name: 'invoice' },
  );

  /** Takes the version whose documents the form makes. */
  constructor(private readonly templateId: TemplateId) {
    this.reviewInvoice = makeReview(templateId);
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
    return toDocument(this.templateId, this.invoice());
  }

  /** Fills in every field from an input document. */
  loadDocument(document: unknown): void {
    this.invoice.set(fromDocument(document as SavedInvoice)); // The shell has checked it.
  }
}
