import type { Template } from '@generator/shared';

import body from '../body.liquid';
import styles from '../styles.css';
import { exo2 } from './fonts';
import { type InvoiceInput, invoiceInputSchema, templateId } from './input';
import { presentInvoice } from './presentation';

/** Invoice / Szamlazz Hu / 0001, the invoice that the service of this name makes for the sellers who use it. */
export const szamlazzHu0001: Template<InvoiceInput> = {
  id: templateId,
  inputSchema: invoiceInputSchema,
  body,
  styles,
  fonts: exo2,
  present: presentInvoice,
};
