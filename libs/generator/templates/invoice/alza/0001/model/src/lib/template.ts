import type { Template } from '@generator/shared';
import { arimo } from '@generator/shared/arimo';

import body from '../body.liquid';
import styles from '../styles.css';
import { type InvoiceInput, templateId } from './fields';
import { slantedArimo, tinos } from './fonts';
import { invoiceInputSchema } from './input';
import { presentInvoice } from './presentation';

/** Invoice / Alza / 0001, the invoice and the credit note of the web shop of this name. */
export const alza0001: Template<InvoiceInput> = {
  id: templateId,
  inputSchema: invoiceInputSchema,
  body,
  styles,
  fonts: [...arimo, ...slantedArimo, tinos],
  present: presentInvoice,
};
