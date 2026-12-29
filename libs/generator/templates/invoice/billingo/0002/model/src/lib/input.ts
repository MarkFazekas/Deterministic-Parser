import { alsoChecked, commonFields, findVatProblems, imageRule, isBlank } from '@generator/invoice-billingo-model';
import { type FieldProblem, formatTemplateId, type TemplateId } from '@generator/shared';
import { dateSchema, logoSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { defaultSettings, settingsSchema } from './settings';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'billingo', version: '0002' };

/** Every field of the input document, before the checks that need more than one of them. */
export const fieldsSchema = z.strictObject({
  template: z
    .literal(formatTemplateId(templateId))
    .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
  ...commonFields,
  settings: settingsSchema.default(defaultSettings).meta({
    description: 'What the document is for and how it looks. Each setting that is left out keeps its default.',
  }),
  logo: logoSchema.optional().meta({
    description:
      'Logo of the seller, printed at the top right of every page, at most 173 points wide and 72 high: ' +
      `${imageRule} Without it the space stays empty.`,
  }),
  referenceNumber: textSchema.default('').meta({
    description:
      'Number of the advance invoice that this invoice settles, such as "RP-2028-309", printed as the first line of ' +
      `the comment after "Reference invoice number:". Without it the line is not printed. ${alsoChecked}an advance ` +
      'invoice cannot have it.',
  }),
  customerTaxNumber: textSchema.default('').meta({
    description:
      'Tax number of the buyer, such as "00000200-0-00", printed after "VAT ID:", or without a label unless the ' +
      'setting design is "newest". Without it the line is not printed, as for a private person.',
  }),
  issueDate: dateSchema.optional().meta({
    description:
      'Day of the document, as YYYY-MM-DD. "2028-02-09" is printed as "2028. 02. 09." below "ISSUE DATE:". Without it ' +
      'its place stays empty; today is never filled in.',
  }),
});

/** The input document of this template version. */
export const invoiceInputSchema = fieldsSchema
  .superRefine((input, context) => {
    // Zod gets here even with a wrong field.
    if (context.issues.length > 0) {
      return;
    }
    for (const { path, message } of findProblems(input)) {
      context.addIssue({ code: 'custom', path: [...path], message });
    }
  })
  .meta({
    title: 'Invoice / Billingo / 0002',
    description:
      'Input document of the invoice or advance invoice that an invoicing service makes for its users in its older ' +
      'design with grey lines, used from 2020 to 2025, printed on A4 with English labels. Everything that identifies ' +
      'the seller or the service is a field. A unit price prints with all its decimals. The net amount and the value ' +
      'added tax of a row are rounded half away from zero as the setting rounding says. All totals are sums of ' +
      'rounded amounts; with the rounding "two-decimals" each total in forints is rounded once more to a whole ' +
      'number, so the net total and the tax can differ from the total by 1. Every page repeats the title, the ' +
      'number, the logo and the bottom. Numbers are strings, so that they stay exact. Also checked, but not ' +
      'expressed in this JSON Schema: no text contains control characters other than tabs and line breaks, or broken ' +
      'Unicode (half of a surrogate pair), and the fields whose descriptions say so have rules that need more than ' +
      'one field. Those are checked only once all fields are valid by themselves. Not reported: of a key that is ' +
      'written twice in one object, only the last value counts.',
  });

/** A validated input document, with a default for each setting, text, number and list that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;

/** Finds the values that do not fit the settings or each other. */
export function findProblems({ settings, referenceNumber, items }: InvoiceInput): FieldProblem[] {
  const vatProblems = findVatProblems(items);
  return settings.kind === 'invoice' || isBlank(referenceNumber)
    ? vatProblems
    : [{ path: ['referenceNumber'], message: 'Must be left out: an advance invoice cannot have it' }, ...vatProblems];
}
