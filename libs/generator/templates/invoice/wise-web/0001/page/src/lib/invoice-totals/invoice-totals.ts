import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import type { PrintedAmounts } from '@generator/invoice-wise-web-0001-model';

/** The calculated totals, written as on the invoice. Nobody can edit them. */
@Component({
  selector: 'gen-invoice-totals',
  templateUrl: './invoice-totals.html',
  styleUrl: './invoice-totals.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class InvoiceTotals {
  readonly amounts = input.required<PrintedAmounts>();
  /** Whether a number is wrong, so that the totals will still change. */
  readonly preliminary = input.required<boolean>();
}
