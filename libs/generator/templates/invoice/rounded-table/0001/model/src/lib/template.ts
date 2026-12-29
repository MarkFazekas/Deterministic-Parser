import type { Template } from '@generator/shared';
import { arimo } from '@generator/shared/arimo';

import body from '../body.liquid';
import styles from '../styles.css';
import { type InvoiceInput, invoiceInputSchema, templateId } from './input';
import { presentInvoice } from './presentation';

/** Invoice / Rounded Table / 0001, the invoice and the credit invoice of a web shop. */
export const roundedTable0001: Template<InvoiceInput> = {
  id: templateId,
  inputSchema: invoiceInputSchema,
  body,
  styles,
  fonts: arimo,
  present: presentInvoice,
};
