import type { FontFace, Template } from '@generator/shared';
import { arimo } from '@generator/shared/arimo';

import body from '../body.liquid';
import styles from '../styles.css';
import { type InvoiceInput, invoiceInputSchema, templateId } from './input';
import { presentInvoice } from './presentation';

/**
 * Only the regular weight: the original draws its bold text from it too, so the browser has to do the same. The
 * original has Arial Unicode MS, whose letters are as wide as those of Arial.
 */
const fonts: readonly FontFace[] = arimo
  .filter(({ weight }) => weight === 400)
  .map((font) => ({ ...font, standsInFor: 'Arial Unicode MS' }));

/** Invoice / Dhl Duty / 0001, the invoice of a carrier for a shipment with customs charges. */
export const dhlDuty0001: Template<InvoiceInput> = {
  id: templateId,
  inputSchema: invoiceInputSchema,
  body,
  styles,
  fonts,
  present: presentInvoice,
};
