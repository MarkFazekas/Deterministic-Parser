import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import type { FieldTree } from '@angular/forms/signals';
import { describeDate, InputField } from '@generator/form';
import type { PrintedDates } from '@generator/invoice-billingo-model';

import { sharedLabels } from '../labels';

/** The dates of a document and the way of the payment, with the dates as they print. */
@Component({
  selector: 'gen-dates-fields',
  imports: [InputField],
  templateUrl: './dates-fields.html',
  styleUrl: './dates-fields.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class DatesFields {
  readonly form = input.required<Readonly<Record<keyof PrintedDates | 'paymentMethod', FieldTree<string>>>>();
  readonly dates = input.required<PrintedDates>();

  protected readonly describeDate = describeDate;
  protected readonly labels = sharedLabels;
}
