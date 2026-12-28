import type { Template } from '@generator/shared';
import { arimo } from '@generator/shared/arimo';

import body from '../body.liquid';
import styles from '../styles.css';
import { type ReceiptInput, receiptInputSchema, templateId } from './input';
import { presentReceipt } from './presentation';

/** Invoice / Teachable / 0001, the receipt that Teachable shows the buyer of a course. */
export const teachable0001: Template<ReceiptInput> = {
  id: templateId,
  inputSchema: receiptInputSchema,
  body,
  styles,
  fonts: arimo,
  present: presentReceipt,
};
