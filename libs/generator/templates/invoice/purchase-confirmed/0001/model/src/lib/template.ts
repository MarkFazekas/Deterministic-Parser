import type { Template } from '@generator/shared';
import { arimo } from '@generator/shared/arimo';

import body from '../body.liquid';
import styles from '../styles.css';
import { type ReceiptInput, receiptInputSchema, templateId } from './input';
import { presentReceipt } from './presentation';

/** Invoice / Purchase Confirmed / 0001, the receipt "Your purchase is confirmed" of an online course. */
export const purchaseConfirmed0001: Template<ReceiptInput> = {
  id: templateId,
  inputSchema: receiptInputSchema,
  body,
  styles,
  fonts: arimo,
  present: presentReceipt,
};
