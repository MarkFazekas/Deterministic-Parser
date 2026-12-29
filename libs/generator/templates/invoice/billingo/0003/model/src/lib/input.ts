import { commonFields, findVatProblems, imageRule } from '@generator/invoice-billingo-model';
import { formatTemplateId, type TemplateId } from '@generator/shared';
import { dateSchema, logoSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { defaultSettings, settingsSchema } from './settings';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'billingo', version: '0003' };

/** Every field of the input document, before the checks that need more than one of them. */
export const fieldsSchema = z.strictObject({
  template: z
    .literal(formatTemplateId(templateId))
    .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
  ...commonFields,
  settings: settingsSchema.default(defaultSettings).meta({
    description: 'What the document is for and whether it is paid. Each setting that is left out keeps its default.',
  }),
  logo: logoSchema.optional().meta({
    description:
      'Logo of the seller, printed at the top left of every page, at most 180 points wide and 60.6 high: ' +
      `${imageRule} With it the title and the number stand in the right half of the page, without it at the left edge.`,
  }),
  customerTaxNumber: textSchema.default('').meta({
    description:
      'Tax number of the buyer, such as "00000200-0-00", printed without a label as the last line of the address. ' +
      'Without it the line is not printed, as for a private person.',
  }),
  issueDate: dateSchema.optional().meta({
    description:
      'Day of the document, as YYYY-MM-DD. "2028-02-09" is printed as "2028. 02. 09." below "ISSUE DATE:", or below ' +
      '"PROFORMA DATE:" in a proforma. Without it its place stays empty; today is never filled in.',
  }),
  comment: textSchema.default('').meta({
    description:
      'Text below the totals, such as "Paddles float.\\nPlease test it.", printed below a line and "COMMENT". A line ' +
      'break (\\n) starts a new line. Without it and without the setting paid, the line and the heading are not ' +
      'printed either.',
  }),
  serviceLogo: logoSchema.optional().meta({
    description:
      'Logo of the invoicing service, printed at the bottom right of every page, at most 72 points wide and 18.6 ' +
      `high: ${imageRule} Without it the space stays empty.`,
  }),
});

/** The input document of this template version. */
export const invoiceInputSchema = fieldsSchema
  .superRefine((input, context) => {
    // Zod gets here even with a wrong field.
    if (context.issues.length > 0) {
      return;
    }
    for (const { path, message } of findVatProblems(input.items)) {
      context.addIssue({ code: 'custom', path: [...path], message });
    }
  })
  .meta({
    title: 'Invoice / Billingo / 0003',
    description:
      'Input document of the electronic invoice or proforma that an invoicing service makes for its users in its ' +
      'blue design, seen from 2023 to 2024, printed on A4 with English labels. Everything that identifies the seller ' +
      'or the service is a field. The net amount and the value added tax of a row are rounded half away from zero to ' +
      'the decimals that ISO 4217 gives the currency, two for forints, and all totals are sums of these amounts. ' +
      'Every amount in forints, also a unit price, is then printed as a whole number, so the printed amounts can ' +
      'differ from the printed totals by a few forints. In other currencies the printed amounts have those decimals. ' +
      'Every page repeats the title, the number, the logo and the bottom. Numbers are strings, so that they stay ' +
      'exact. Also checked, but not expressed in this JSON Schema: no text contains control characters other than ' +
      'tabs and line breaks, or broken Unicode (half of a surrogate pair), and the fields whose descriptions say so ' +
      'have rules that need more than one field. Those are checked only once all fields are valid by themselves. Not ' +
      'reported: of a key that is written twice in one object, only the last value counts.',
  });

/** A validated input document, with a default for each setting, text, number and list that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;
