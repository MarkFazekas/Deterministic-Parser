import type { Template } from '@generator/shared';

import body from '../body.liquid';
import styles from '../styles.css';
import { fonts } from './fonts';
import { type InvoiceInput, invoiceInputSchema, templateId } from './input';
import { presentInvoice } from './presentation';

/** Invoice / Exotic India / 0001, the invoice of the web shop Exotic India. */
export const exoticIndia0001: Template<InvoiceInput> = {
  id: templateId,
  inputSchema: invoiceInputSchema,
  body,
  styles,
  fonts,
  present: presentInvoice,
};
