import type { Template } from '@generator/shared';
import { arimo } from '@generator/shared/arimo';

import body from '../body.liquid';
import styles from '../styles.css';
import { measuredGrotesque } from './fonts';
import { templateId, type TransactionInput, transactionInputSchema } from './input';
import { presentTransaction } from './presentation';

/** Invoice / Transaction Details / 0001, the page of a payment provider about one payment, as the buyer prints it. */
export const transactionDetails0001: Template<TransactionInput> = {
  id: templateId,
  inputSchema: transactionInputSchema,
  body,
  styles,
  fonts: [...measuredGrotesque, ...arimo],
  present: presentTransaction,
};
