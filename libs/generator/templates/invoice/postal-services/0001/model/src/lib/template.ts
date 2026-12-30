import type { Template } from '@generator/shared';

import body from '../body.liquid';
import styles from '../styles.css';
import { fonts } from './fonts';
import { type InvoiceInput, invoiceInputSchema, templateId } from './input';
import { presentInvoice } from './presentation';

/** Invoice / Postal Services / 0001, the invoice of a postal company with the values of each post office behind it. */
export const postalServices0001: Template<InvoiceInput> = {
  id: templateId,
  inputSchema: invoiceInputSchema,
  body,
  styles,
  fonts,
  present: presentInvoice,
};
