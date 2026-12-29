import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import type { FieldTree, ReadonlyFieldTree } from '@angular/forms/signals';
import { InputField, LogoField, OpenPoints, Totals } from '@generator/form';
import type { PrintedAmounts } from '@generator/invoice-billingo-model';

import type { InvoiceTexts, ItemData } from '../invoice-data';
import { ItemsList } from '../items-list/items-list';
import { sharedLabels } from '../labels';

/** The part of a form that the sections show. */
type SharedForm = ReadonlyFieldTree<unknown> &
  Readonly<Record<keyof InvoiceTexts, FieldTree<string>>> & {
    readonly currency: ReadonlyFieldTree<string>;
    readonly items: FieldTree<readonly ItemData[]>;
  };

/**
 * The sections of a form below the one about the document, which every version has. What stands inside it prints among
 * the fields about the buyer.
 */
@Component({
  selector: 'gen-invoice-sections',
  imports: [InputField, ItemsList, LogoField, OpenPoints, Totals],
  templateUrl: './invoice-sections.html',
  styleUrl: './invoice-sections.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class InvoiceSections {
  readonly form = input.required<SharedForm>();
  readonly amounts = input.required<PrintedAmounts>();
  /** Says where the logo of the seller prints. */
  readonly logoHint = input('Prints at the top right of every page.');
  /** Whether the document needs the number of an earlier one, which is empty. */
  readonly isReferenceMissing = input(false);

  protected readonly labels = sharedLabels;

  protected readonly totals = computed(() => {
    const { net, vatGroups, total } = this.amounts();
    return [
      { label: 'Net total', value: net },
      ...vatGroups.map(({ name, vat }) => ({ label: name.replace(/:$/, ''), value: vat })),
      { label: 'Total due', value: total },
    ];
  });

  /** Whether a number is wrong, so that the totals will still change. */
  protected readonly arePreliminary = computed(() =>
    [...this.form().items].some((item) =>
      [item.quantity, item.unitCost, item.vatRate].some((field) => field().invalid()),
    ),
  );

  protected readonly missing = computed(() => {
    const { documentNumber, referenceNumber, issueDate, dueDate, sellerName, customerName, items } = this.form();
    return [
      { label: sharedLabels.documentNumber, field: documentNumber, isEmpty: isBlank(documentNumber) },
      { label: sharedLabels.referenceNumber, field: referenceNumber, isEmpty: this.isReferenceMissing() },
      { label: sharedLabels.issueDate, field: issueDate, isEmpty: isBlank(issueDate) },
      { label: sharedLabels.dueDate, field: dueDate, isEmpty: isBlank(dueDate) },
      { label: sharedLabels.sellerName, field: sellerName, isEmpty: isBlank(sellerName) },
      { label: sharedLabels.customerName, field: customerName, isEmpty: isBlank(customerName) },
      {
        label: sharedLabels.items,
        field: items,
        isEmpty: items()
          .value()
          .every(({ description }) => description.trim() === ''),
      },
    ].filter(({ isEmpty }) => isEmpty);
  });
}

function isBlank(field: FieldTree<string>): boolean {
  return field().value().trim() === '';
}
