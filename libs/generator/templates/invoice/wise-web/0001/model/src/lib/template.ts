import type { Template } from '@generator/shared';
import { arimo } from '@generator/shared/model';

import body from '../body.liquid';
import styles from '../styles.css';
import { type InvoiceInput, invoiceInputSchema, templateId } from './input';
import { presentInvoice } from './presentation';

/** Invoice / Wise Web / 0001, the design of the Wise invoice generator on the web. */
export const wiseWeb0001: Template<InvoiceInput> = {
  id: templateId,
  inputSchema: invoiceInputSchema,
  body,
  styles,
  fonts: arimo,
  present: presentInvoice,
};
