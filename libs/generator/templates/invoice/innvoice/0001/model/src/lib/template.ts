import type { Template } from '@generator/shared';

import body from '../body.liquid';
import styles from '../styles.css';
import { fonts } from './fonts';
import { type InvoiceInput, invoiceInputSchema, templateId } from './input';
import { presentInvoice } from './presentation';

/** Invoice / Innvoice / 0001, the invoice and the proforma that an invoicing service makes for its users. */
export const innvoice0001: Template<InvoiceInput> = {
  id: templateId,
  inputSchema: invoiceInputSchema,
  body,
  styles,
  fonts,
  present: presentInvoice,
};
