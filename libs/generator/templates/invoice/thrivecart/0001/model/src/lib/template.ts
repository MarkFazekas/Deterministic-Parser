import type { Template } from '@generator/shared';
import { dejaVuSans } from '@generator/shared/dejavu-sans';

import body from '../body.liquid';
import styles from '../styles.css';
import { type InvoiceInput, invoiceInputSchema, templateId } from './input';
import { presentInvoice } from './presentation';

/** Invoice / ThriveCart / 0001, the invoice of the checkout software ThriveCart. */
export const thrivecart0001: Template<InvoiceInput> = {
  id: templateId,
  inputSchema: invoiceInputSchema,
  body,
  styles,
  fonts: dejaVuSans,
  present: presentInvoice,
};
