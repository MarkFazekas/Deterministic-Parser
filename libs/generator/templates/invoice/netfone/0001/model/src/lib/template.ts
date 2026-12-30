import type { Template } from '@generator/shared';

import body from '../body.liquid';
import styles from '../styles.css';
import { dejaVuSansCondensed } from './fonts';
import { type InvoiceInput, invoiceInputSchema, templateId } from './input';
import { presentInvoice } from './presentation';

/** Invoice / Netfone / 0001, the monthly invoice of a telephone company. */
export const netfone0001: Template<InvoiceInput> = {
  id: templateId,
  inputSchema: invoiceInputSchema,
  body,
  styles,
  fonts: dejaVuSansCondensed,
  present: presentInvoice,
};
