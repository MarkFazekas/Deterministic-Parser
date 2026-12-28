import type { Template } from '@generator/shared';
import { robotoRegular } from '@generator/shared/roboto';

import body from '../body.liquid';
import styles from '../styles.css';
import { type StatementInput, statementInputSchema, templateId } from './input';
import { presentStatement } from './presentation';

/** Transaction Statement / Card Payment / 0001, a bank's confirmation of one card payment. */
export const cardPayment0001: Template<StatementInput> = {
  id: templateId,
  inputSchema: statementInputSchema,
  body,
  styles,
  // Only the regular weight: the original draws its bold text from it too, so the browser has to do the same.
  fonts: [robotoRegular],
  present: presentStatement,
};
