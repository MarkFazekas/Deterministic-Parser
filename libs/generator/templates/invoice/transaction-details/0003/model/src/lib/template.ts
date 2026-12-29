import type { Template } from '@generator/shared';
import { arimo } from '@generator/shared/arimo';

import body from '../body.liquid';
import styles from '../styles.css';
import { measuredHumanist } from './fonts';
import { templateId, type TransactionInput, transactionInputSchema } from './input';
import { presentTransaction } from './presentation';

/** Invoice / Transaction Details / 0003, the oldest design of the page of a payment provider, with grey bands. */
export const transactionDetails0003: Template<TransactionInput> = {
  id: templateId,
  inputSchema: transactionInputSchema,
  body,
  styles,
  fonts: [...measuredHumanist, ...arimo],
  present: presentTransaction,
};
