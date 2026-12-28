import type { FontFace, Template } from '@generator/shared';
import { arimo } from '@generator/shared/arimo';

import body from '../body.liquid';
import tinosRegular from '../fonts/tinos/tinos-regular.woff2';
import styles from '../styles.css';
import { type InvoiceInput, templateId } from './fields';
import { invoiceInputSchema } from './input';
import { presentInvoice } from './presentation';

/** The free font with the letter widths of Times New Roman, for the footer. */
const tinos: FontFace = { family: 'Tinos', standsInFor: 'Times New Roman', weight: 400, woff2: tinosRegular };

/** Invoice / elopage / 0001, the invoice of the sales platform elopage, with a page for the payment. */
export const elopage0001: Template<InvoiceInput> = {
  id: templateId,
  inputSchema: invoiceInputSchema,
  body,
  styles,
  fonts: [...arimo, tinos],
  present: presentInvoice,
};
