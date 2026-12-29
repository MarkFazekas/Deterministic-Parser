import type { Template } from '@generator/shared';

import body from '../body.liquid';
import styles from '../styles.css';
import { roboto1 } from './fonts';
import { type InvoiceInput, invoiceInputSchema, templateId } from './input';
import { presentInvoice } from './presentation';

/** Invoice / Nav Online / 0001, the invoice that a free invoicing tool on the web makes for the sellers who use it. */
export const navOnline0001: Template<InvoiceInput> = {
  id: templateId,
  inputSchema: invoiceInputSchema,
  body,
  styles,
  fonts: roboto1,
  present: presentInvoice,
};
