import { ChangeDetectionStrategy, Component } from '@angular/core';
import { stripe0003 } from '@generator/invoice-stripe-0003-model';
import { InvoiceEditor, StripeForm } from '@generator/invoice-stripe-page';
import type { TemplatePage } from '@generator/shared';

/** The form of Invoice / Stripe / 0003, which all versions share. */
@Component({
  selector: 'gen-stripe-0003-page',
  imports: [StripeForm],
  templateUrl: './stripe-page.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class StripePage extends InvoiceEditor implements TemplatePage {
  constructor() {
    super(stripe0003.id);
  }
}
