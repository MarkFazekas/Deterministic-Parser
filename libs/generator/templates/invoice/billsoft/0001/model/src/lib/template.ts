import type { Template } from '@generator/shared';

import body from '../body.liquid';
import styles from '../styles.css';
import { dejaVuSansCondensed } from './fonts';
import { type InvoiceInput, invoiceInputSchema, templateId } from './input';
import { presentInvoice } from './presentation';

/** Invoice / Billsoft / 0001, the invoice and the proforma of an invoicing program. */
export const billsoft0001: Template<InvoiceInput> = {
  id: templateId,
  inputSchema: invoiceInputSchema,
  body,
  styles,
  fonts: dejaVuSansCondensed,
  present: presentInvoice,
};
