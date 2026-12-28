import type { Template } from '@generator/shared';
import { arimo } from '@generator/shared/arimo';

import body from '../body.liquid';
import styles from '../styles.css';
import { measuredSans } from './fonts';
import { type InvoiceInput, invoiceInputSchema, templateId } from './input';
import { presentInvoice } from './presentation';

/** Invoice / Shift Network / 0001, the invoice that The Shift Network sends by e-mail, as the buyer prints it. */
export const shiftNetwork0001: Template<InvoiceInput> = {
  id: templateId,
  inputSchema: invoiceInputSchema,
  body,
  styles,
  fonts: [...arimo, ...measuredSans],
  present: presentInvoice,
};
