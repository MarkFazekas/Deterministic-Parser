import { alsoChecked, commonFields, findVatProblems, imageRule, isBlank } from '@generator/invoice-billingo-model';
import { type FieldProblem, formatTemplateId, type TemplateId } from '@generator/shared';
import { dateSchema, logoSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { defaultSettings, settingsSchema } from './settings';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'billingo', version: '0001' };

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
      'Logo of the seller, printed at the top right of every page, at most 180 points wide and 60.6 high: ' +
      `${imageRule} Without it the space stays empty.`,
  }),
  referenceNumber: textSchema.default('').meta({
    description:
      'Number of the document that this one follows, printed as the first line of the comment: an invoice has "Based on ' +
      'proforma RP-P-57", and a corrective invoice "Reference invoice number: RP-2028-316". Without it the line is not ' +
      `printed. ${alsoChecked}a proforma cannot have it.`,
  }),
  customerTaxNumber: textSchema.default('').meta({
    description:
      'Tax number of the buyer, such as "00000200-0-00", printed after "VAT ID:", or without a label with the setting ' +
      'design "earlier". Without it the line is not printed, as for a private person.',
  }),
  issueDate: dateSchema.optional().meta({
    description:
      'Day of the document, as YYYY-MM-DD. "2028-02-09" is printed as "2028. 02. 09." after "ISSUE DATE:", or after ' +
      '"PROFORMA DATE:" in a proforma. Without it the line is not printed; today is never filled in.',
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
    title: 'Invoice / Billingo / 0001',
    description:
      'Input document of the invoice, proforma or corrective invoice that an invoicing service makes for its users, ' +
      'as of 2026, printed on A4 with English labels. Everything that identifies the seller or the service is a ' +
      'field. A unit price prints with all its decimals. The net amount and the value added tax of a row are rounded ' +
      'half away from zero to the decimals that ISO 4217 gives the currency. All totals are sums of rounded amounts; ' +
      'in forints each is rounded once more to a whole number, so the net total and the tax can differ from the ' +
      'total by 1. Every page repeats the title, the number, the logo and the bottom. Numbers are strings, so that ' +
      'they stay exact. Also checked, but not expressed in this JSON Schema: no text contains control characters ' +
      'other than tabs and line breaks, or broken Unicode (half of a surrogate pair), and the fields whose ' +
      'descriptions say so have rules that need more than one field. Those are checked only once all fields are ' +
      'valid by themselves. Not reported: of a key that is written twice in one object, only the last value counts.',
  });

/** A validated input document, with a default for each setting, text, number and list that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;

/** Finds the values that do not fit the settings or each other. */
export function findProblems({ settings, referenceNumber, items }: InvoiceInput): FieldProblem[] {
  const isProforma = settings.kind === 'proforma';
  const problems: [boolean, FieldProblem][] = [
    [
      settings.electronic && isProforma,
      { path: ['settings', 'electronic'], message: 'Must be false: a proforma cannot be electronic' },
    ],
    [
      !isBlank(referenceNumber) && isProforma,
      { path: ['referenceNumber'], message: 'Must be left out: a proforma cannot have it' },
    ],
  ];
  return [...problems.filter(([isWrong]) => isWrong).map(([, problem]) => problem), ...findVatProblems(items)];
}
