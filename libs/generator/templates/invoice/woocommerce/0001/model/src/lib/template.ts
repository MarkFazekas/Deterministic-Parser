import type { Template } from '@generator/shared';
import { openSans } from '@generator/shared/open-sans';

import body from '../body.liquid';
import styles from '../styles.css';
import { type InvoiceInput, invoiceInputSchema, templateId } from './input';
import { presentInvoice } from './presentation';

/** Invoice / WooCommerce / 0001, the invoice of web shops that run on WooCommerce. */
export const woocommerce0001: Template<InvoiceInput> = {
  id: templateId,
  inputSchema: invoiceInputSchema,
  body,
  styles,
  fonts: openSans,
  present: presentInvoice,
};
