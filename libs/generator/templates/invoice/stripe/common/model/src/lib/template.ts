import type { Template, TemplateId } from '@generator/shared';
import { inter } from '@generator/shared/inter';

import body from '../body.liquid';
import styles from '../styles.css';
import { type InvoiceInput, makeInputSchema } from './input';
import { presentInvoice } from './presentation';

/** What makes one version of the template different from the others. */
export interface InvoiceDesign {
  /** Such as `0001`. */
  readonly version: string;
  /** When Stripe used the design, such as `from March 2025 on`. */
  readonly period: string;
  /** The measures that the common styles need as custom properties, and rules that change those styles. */
  readonly measures: string;
  /** Whether the column of the amounts is at least as wide as the amount due. */
  readonly isAmountAsWideAsTotal: boolean;
}

/** Makes one version of the template. All versions share the fields, the calculation, the body and most styles. */
export function makeTemplate({
  version,
  period,
  measures,
  isAmountAsWideAsTotal,
}: InvoiceDesign): Template<InvoiceInput> {
  const id: TemplateId = { documentType: 'invoice', name: 'stripe', version };
  return {
    id,
    inputSchema: makeInputSchema({ id, period }),
    body,
    styles: `${styles}\n${measures}`,
    fonts: inter,
    present: (input) => presentInvoice(input, isAmountAsWideAsTotal),
  };
}
