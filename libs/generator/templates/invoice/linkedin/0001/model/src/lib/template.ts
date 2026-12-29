import type { Template } from '@generator/shared';
import { arimo } from '@generator/shared/arimo';

import body from '../body.liquid';
import styles from '../styles.css';
import { measuredGeometric } from './fonts';
import { type InvoiceInput, invoiceInputSchema, templateId } from './input';
import { presentInvoice } from './presentation';

/** Invoice / LinkedIn / 0001, the tax invoice that LinkedIn makes for a subscription. */
export const linkedin0001: Template<InvoiceInput> = {
  id: templateId,
  inputSchema: invoiceInputSchema,
  body,
  styles,
  fonts: [...measuredGeometric, ...arimo],
  present: presentInvoice,
};
