import { formatTemplateId, type TemplateId } from '@generator/shared';
import * as z from 'zod';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'wise-web', version: '0001' };

/** A decimal number in a string. The length limits keep every line amount within the width of the page. */
function decimalSchema(maxIntegerDigits: number): z.ZodString {
  const pattern = new RegExp(String.raw`^(?:0|[1-9]\d{0,${String(maxIntegerDigits - 1)}})(?:\.\d{1,6})?$`);
  const error =
    'Must be a decimal number in quotes, such as "1249.50", without sign, exponent or thousands separator, ' +
    `with at most ${String(maxIntegerDigits)} digits before the point and 6 after it`;
  return z.string({ error }).regex(pattern, { error });
}

/** Free text. HTML cannot carry control characters other than tabs and line breaks, nor half surrogate pairs. */
const textSchema = z
  .string()
  .regex(/^(?:[^\p{Cc}\p{Cs}]|[\t\n\r])*$/u, { error: 'Must not contain control characters or broken Unicode' });

const dateSchema = z.iso.date({ error: 'Must be an existing date in the form "2026-12-27"' });

const itemSchema = z.strictObject({
  description: textSchema.default(''),
  unitCost: decimalSchema(12),
  quantity: decimalSchema(9),
});

/** The input document of this template version. */
export const invoiceInputSchema = z.strictObject({
  template: z.literal(formatTemplateId(templateId)),
  currency: z.literal('USD'),
  invoiceNumber: textSchema.default(''),
  purchaseOrder: textSchema.default(''),
  issueDate: dateSchema.optional(),
  dueDate: dateSchema.optional(),
  companyDetails: textSchema.default(''),
  billTo: textSchema.default(''),
  items: z.array(itemSchema).default([]),
  terms: textSchema.default(''),
  bankDetails: textSchema.default(''),
});

/** A validated input document, with an empty value for each text that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;
