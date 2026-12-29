import type { Template } from '@generator/shared';

import body from '../body.liquid';
import styles from '../styles.css';
import { arimoNarrow } from './fonts';
import { type InvoiceInput, invoiceInputSchema, templateId } from './input';
import { presentInvoice } from './presentation';

/** Invoice / Billzone / 0001, the electronic invoice that the invoicing service of this name makes for its users. */
export const billzone0001: Template<InvoiceInput> = {
  id: templateId,
  inputSchema: invoiceInputSchema,
  body,
  styles,
  fonts: arimoNarrow,
  present: presentInvoice,
};
