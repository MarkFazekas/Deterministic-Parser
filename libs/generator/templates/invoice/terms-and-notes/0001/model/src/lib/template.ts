import type { Template } from '@generator/shared';
import { arimo } from '@generator/shared/arimo';

import body from '../body.liquid';
import styles from '../styles.css';
import { measuredFranklin } from './fonts';
import { type ReceiptInput, receiptInputSchema, templateId } from './input';
import { presentReceipt } from './presentation';

/** Invoice / Terms and Notes / 0001, the receipt of an online course that ends with "Terms & Notes". */
export const termsAndNotes0001: Template<ReceiptInput> = {
  id: templateId,
  inputSchema: receiptInputSchema,
  body,
  styles,
  fonts: [...measuredFranklin, ...arimo],
  present: presentReceipt,
};
