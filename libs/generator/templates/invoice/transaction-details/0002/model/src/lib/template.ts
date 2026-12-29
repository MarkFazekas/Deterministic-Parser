import type { Template } from '@generator/shared';
import { arimo } from '@generator/shared/arimo';

import body from '../body.liquid';
import styles from '../styles.css';
import { templateId, type TransactionInput, transactionInputSchema } from './input';
import { presentTransaction } from './presentation';

/** Invoice / Transaction Details / 0002, the older design of the page of a payment provider, with boxed tables. */
export const transactionDetails0002: Template<TransactionInput> = {
  id: templateId,
  inputSchema: transactionInputSchema,
  body,
  styles,
  fonts: arimo,
  present: presentTransaction,
};
