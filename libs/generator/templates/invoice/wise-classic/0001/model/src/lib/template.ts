import type { Template } from '@generator/shared';
import { arimo } from '@generator/shared/model';

import body from '../body.liquid';
import roboto from '../fonts/roboto-regular.woff2';
import styles from '../styles.css';
import { type InvoiceInput, invoiceInputSchema, templateId } from './input';
import { presentInvoice } from './presentation';

/** Invoice / Wise Classic / 0001, the design of the invoice that Wise offers as a Word file. */
export const wiseClassic0001: Template<InvoiceInput> = {
  id: templateId,
  inputSchema: invoiceInputSchema,
  body,
  styles,
  fonts: [...arimo, { family: 'Roboto', weight: 400, woff2: roboto }],
  present: presentInvoice,
};
