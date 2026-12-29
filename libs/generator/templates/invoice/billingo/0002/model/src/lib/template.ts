import type { Template } from '@generator/shared';

import body from '../body.liquid';
import styles from '../styles.css';
import { fonts } from './fonts';
import { type InvoiceInput, invoiceInputSchema, templateId } from './input';
import { presentInvoice } from './presentation';

/** Invoice / Billingo / 0002, the older design of the invoice, with grey lines. */
export const billingo0002: Template<InvoiceInput> = {
  id: templateId,
  inputSchema: invoiceInputSchema,
  body,
  styles,
  fonts,
  present: presentInvoice,
};
