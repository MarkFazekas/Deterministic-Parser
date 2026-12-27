import type { Template } from '@generator/shared';

import body from '../body.liquid';
import arimoBold from '../fonts/arimo-bold.woff2';
import arimoRegular from '../fonts/arimo-regular.woff2';
import styles from '../styles.css';
import { type InvoiceInput, invoiceInputSchema, templateId } from './input';
import { presentInvoice } from './presentation';

/** Invoice / Wise Web / 0001, the design of the Wise invoice generator on the web. */
export const wiseWeb0001: Template<InvoiceInput> = {
  id: templateId,
  inputSchema: invoiceInputSchema,
  body,
  styles,
  fonts: [
    { family: 'Arimo', standsInFor: 'Arial', weight: 400, woff2: arimoRegular },
    { family: 'Arimo', standsInFor: 'Arial', weight: 700, woff2: arimoBold },
  ],
  present: presentInvoice,
};
