import { ChangeDetectionStrategy, Component } from '@angular/core';
import { stripe0001 } from '@generator/invoice-stripe-0001-model';
import { InvoiceEditor, StripeForm } from '@generator/invoice-stripe-page';
import type { TemplatePage } from '@generator/shared';

/** The form of Invoice / Stripe / 0001, which all versions share. */
@Component({
  selector: 'gen-stripe-0001-page',
  imports: [StripeForm],
  templateUrl: './stripe-page.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class StripePage extends InvoiceEditor implements TemplatePage {
  constructor() {
    super(stripe0001.id);
  }
}
