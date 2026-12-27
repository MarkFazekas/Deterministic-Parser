import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import type { FieldTree } from '@angular/forms/signals';
import { MatButton } from '@angular/material/button';

import { type InvoiceData, isItemUsed } from '../invoice-data';

/** The texts that nearly every invoice needs, by their labels in the form. */
const importantTexts = [
  { key: 'invoiceNumber', label: 'Invoice number' },
  { key: 'companyDetails', label: 'From' },
  { key: 'billTo', label: 'Billed to' },
  { key: 'bankDetails', label: 'Bank account details' },
] as const;

/** Lists what is wrong or still empty in the whole form, and leads to it. An empty field blocks nothing. */
@Component({
  selector: 'gen-open-points',
  imports: [MatButton],
  templateUrl: './open-points.html',
  styleUrl: './open-points.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class OpenPoints {
  readonly form = input.required<FieldTree<InvoiceData>>();

  protected readonly errors = computed(() => this.form()().errorSummary());

  protected readonly missing = computed(() => {
    const form = this.form();
    const texts = importantTexts.map(({ key, label }) => ({
      label,
      field: form[key],
      isEmpty: !form[key]().value().trim(),
    }));
    const isWithoutItems = form
      .items()
      .value()
      .every((item) => !isItemUsed(item));
    return [...texts, { label: 'Items', field: form.items, isEmpty: isWithoutItems }].filter(({ isEmpty }) => isEmpty);
  });

  protected focusFirstError(): void {
    this.errors()[0]?.fieldTree().focusBoundControl();
  }
}
