import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import type { FieldTree } from '@angular/forms/signals';
import { InputField } from '@generator/form';

import { paymentLabels } from '../labels';

/** The fields about the buyer and the seller. */
type PartyField =
  | 'addressStatus'
  | 'billingAddress'
  | 'receiverStatus'
  | 'sellerEmail'
  | 'sellerName'
  | 'sellerPhone'
  | 'sellerWebsite';

/** The sections of a form about the buyer and the seller, which every version has. */
@Component({
  selector: 'gen-parties-fields',
  imports: [InputField],
  templateUrl: './parties-fields.html',
  styleUrl: './parties-fields.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PartiesFields {
  readonly form = input.required<Readonly<Record<PartyField, FieldTree<string>>>>();

  protected readonly labels = paymentLabels;
}
