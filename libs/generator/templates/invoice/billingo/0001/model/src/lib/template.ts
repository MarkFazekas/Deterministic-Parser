import type { Template } from '@generator/shared';

import body from '../body.liquid';
import styles from '../styles.css';
import { fonts } from './fonts';
import { type InvoiceInput, invoiceInputSchema, templateId } from './input';
import { presentInvoice } from './presentation';

/** Invoice / Billingo / 0001, the invoice that the service of this name makes for the sellers who use it. */
export const billingo0001: Template<InvoiceInput> = {
  id: templateId,
  inputSchema: invoiceInputSchema,
  body,
  styles,
  fonts,
  present: presentInvoice,
};
