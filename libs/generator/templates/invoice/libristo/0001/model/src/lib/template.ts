import type { Template } from '@generator/shared';

import body from '../body.liquid';
import styles from '../styles.css';
import { dejaVuSerifCondensed } from './fonts';
import { type InvoiceInput, invoiceInputSchema, templateId } from './input';
import { presentInvoice } from './presentation';

/** Invoice / Libristo / 0001, the invoice and the order confirmation of a web shop. */
export const libristo0001: Template<InvoiceInput> = {
  id: templateId,
  inputSchema: invoiceInputSchema,
  body,
  styles,
  fonts: dejaVuSerifCondensed,
  present: presentInvoice,
};
