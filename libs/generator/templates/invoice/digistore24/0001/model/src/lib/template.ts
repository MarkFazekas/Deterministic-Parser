import type { Template } from '@generator/shared';

import body from '../body.liquid';
import styles from '../styles.css';
import { dejaVuSans } from './fonts';
import { type InvoiceInput, invoiceInputSchema, templateId } from './input';
import { presentInvoice } from './presentation';

/** Invoice / Digistore24 / 0001, the invoice and the credit note of the reseller Digistore24. */
export const digistore240001: Template<InvoiceInput> = {
  id: templateId,
  inputSchema: invoiceInputSchema,
  body,
  styles,
  fonts: dejaVuSans,
  present: presentInvoice,
};
