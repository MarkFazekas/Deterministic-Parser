import type { Template } from '@generator/shared';

import body from '../body.liquid';
import styles from '../styles.css';
import { measuredFriendly } from './fonts';
import { type InvoiceInput, invoiceInputSchema, templateId } from './input';
import { presentInvoice } from './presentation';

/** Invoice / Yettel / 0001, the monthly invoice of a mobile telephone company with its appendix. */
export const yettel0001: Template<InvoiceInput> = {
  id: templateId,
  inputSchema: invoiceInputSchema,
  body,
  styles,
  fonts: measuredFriendly,
  present: presentInvoice,
};
