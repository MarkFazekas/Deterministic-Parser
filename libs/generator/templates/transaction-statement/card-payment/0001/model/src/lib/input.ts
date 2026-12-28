import { currencyDecimals, formatTemplateId, type TemplateId } from '@generator/shared';
import { countDecimals, dateSchema, decimalSchema, logoSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { hasValidCheckDigits } from './iban';

/** The name of this template version. */
export const templateId: TemplateId = {
  documentType: 'transaction-statement',
  name: 'card-payment',
  version: '0001',
};

/** Code of a currency that the template offers. */
export type CurrencyCode = keyof typeof currencyDecimals;

/** The currencies to choose from, by code. */
export const currencyCodes = Object.keys(currencyDecimals) as readonly CurrencyCode[];

/** The rules of an image that JSON Schema cannot express, for the descriptions. */
const imageRules =
  'a PNG or JPEG file as a data URL, "data:image/png;base64,..." or "data:image/jpeg;base64,...". Also checked, but ' +
  'not expressed in this JSON Schema: the Base64 has padding and no line breaks, the file is complete and of the type ' +
  'that the URL names, has at most 5 MB, and is 1 to 5000 pixels wide and high.';

/** A name for the last line of each page, which has room for this length even in the widest letters. */
const footerNameSchema = textSchema.max(100, { error: 'Must have at most 100 characters' });

const contactSchema = z.strictObject(
  {
    title: textSchema.meta({ description: 'What the contact is for, such as "Customer service".' }),
    detail: textSchema.default('').meta({
      description:
        'The phone number, address or hint below the title, in smaller letters, such as "+00 555 0100". Without it ' +
        'only the title is printed.',
    }),
  },
  { error: 'Must be a contact in curly brackets, such as { "title": "Customer service", "detail": "+00 555 0100" }' },
);

const ibanForm = /^[A-Z]{2}\d{2}[A-Z\d]{11,30}$/;

/** Whether the amount and the currency are right, whatever the other fields are. */
function hasAmount({ value, issues }: z.core.ParsePayload): boolean {
  const isDocument = typeof value === 'object' && value !== null && 'amount' in value && 'currency' in value;
  return isDocument && issues.every(({ path }) => path?.[0] !== 'amount' && path?.[0] !== 'currency');
}

/** The input document of this template version. */
export const statementInputSchema = z
  .strictObject({
    template: z
      .literal(formatTemplateId(templateId))
      .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
    currency: z
      .enum(currencyCodes, {
        error: 'Must be the code of an active currency, such as "USD"',
      })
      .meta({
        description:
          'ISO 4217 code of the currency of the account and the amount, such as "USD". Printed in the title "USD ' +
          'Statement" and after the amount.',
      }),
    bankName: footerNameSchema.regex(/\S/, { error: 'Must not be empty' }).meta({
      description:
        'Name of the bank, such as "Example Bank". Printed at the top left if there is no logo and in the copyright ' +
        'line if there is no copyrightHolder. Always part of the title of the PDF.',
    }),
    logo: logoSchema.optional().meta({
      description:
        `Logo of the bank, printed at the top left, at most 95 pt wide and 20.93 pt high: ${imageRules} Without it ` +
        'the name of the bank is printed there.',
    }),
    generatedDate: dateSchema.meta({
      description:
        'Day the statement was made, as YYYY-MM-DD. "2026-12-05" is printed as "Generated on Dec 5, 2026". Its year is ' +
        'also the year of the copyright line.',
    }),
    accountHolder: textSchema.default('').meta({
      description: 'Name of the account holder, such as "Alex Sample". Without it the line is not printed.',
    }),
    address: textSchema.default('').meta({
      description:
        'Address of the account holder, with a line break (\\n) between the lines, such as "12 Sample Street\\n12345\\n' +
        'Example Town". Without it nothing is printed there.',
    }),
    county: textSchema.default('').meta({
      description:
        'County, state or region, printed as the last line of the address, such as "Sample County". Without it the line ' +
        'is not printed.',
    }),
    iban: z
      .string({ error: 'Must be text in quotes' })
      // Not with `abort`, which would also skip the check of the amount.
      .regex(ibanForm, {
        error: 'Must be an IBAN in capital letters and digits without spaces, such as "GB21TEST00000012345678"',
      })
      .refine((iban) => !ibanForm.test(iban) || hasValidCheckDigits(iban), {
        error: 'Must have the right check digits; at least one character of this IBAN is wrong',
      })
      .optional()
      .meta({
        description:
          'IBAN of the account, in capital letters and digits without spaces, such as "GB21TEST00000012345678". Also ' +
          'checked, but not expressed in this JSON Schema: its check digits are right (ISO 13616). The length that ' +
          'its country requires is not checked. Without it the label IBAN is not printed either.',
      }),
    bic: textSchema.default('').meta({
      description: 'BIC of the bank, such as "TESTGB21". Without it the label BIC is not printed either.',
    }),
    accountNumber: textSchema.default('').meta({
      description:
        'National account number, such as "00000012345678". It is not compared with the IBAN. Without it the label ' +
        'Account Number is not printed either.',
    }),
    valueDate: dateSchema.meta({
      description:
        'Day the payment left the account, as YYYY-MM-DD. "2026-12-05" is printed as "Dec 5, 2026". It is not compared ' +
        'with generatedDate.',
    }),
    merchant: textSchema.default('').meta({
      description: 'Who was paid, such as "Example Books". The first line of the description of the payment.',
    }),
    amount: decimalSchema(12).meta({
      description:
        'Amount that left the account, such as "1234.5", without a sign. Printed with the decimals of the currency, but ' +
        'at least two: "1,234.50 USD", "1,234.00 JPY", "1,234.500 KWD". Also checked, but not expressed in this JSON ' +
        'Schema: it has no more decimals than the currency.',
    }),
    paidTo: textSchema.default('').meta({
      description:
        'The merchant as the card network names it, usually with city and country, such as "EXAMPLE BOOKS, ' +
        'Example Town, GBR". Printed after "To: " in small letters. Without it the line is not printed.',
    }),
    cardNumber: z
      .string({ error: 'Must be text in quotes' })
      .regex(/^\d{6}\*{6}\d{4}$/, {
        error:
          'Must be the first six and the last four digits with six asterisks between them, such as ' +
          '"400000******0002"; a full card number is not accepted',
      })
      .optional()
      .meta({
        description:
          'The first six and the last four digits of the card with six asterisks between them, such as ' +
          '"400000******0002". A full card number is not accepted. Printed after "Card: " in small letters. Without it ' +
          'the line is not printed.',
      }),
    authorizationCode: textSchema.default('').meta({
      description:
        'Code with which the payment was approved, such as "A1B2C3". Printed after "Authorization code: " in small ' +
        'letters. Without it the line is not printed.',
    }),
    qrImage: logoSchema.optional().meta({
      description:
        `Image of a QR code for the help of the bank, printed in the footer as a square of 28.5 pt: ${imageRules} ` +
        'Its content is not checked. Without it no image is printed.',
    }),
    contacts: z.array(contactSchema, { error: 'Must be a list of contacts in square brackets' }).default([]).meta({
      description: 'Ways to reach the bank, printed in the footer in this order. Without it none is printed.',
    }),
    legalText: textSchema.default('').meta({
      description:
        'Legal text of the footer, such as "See our terms [here].". Text in square brackets is printed as a link, blue ' +
        'and underlined, without the brackets; the PDF does not open an address. Line breaks (\\n) are kept. Without ' +
        'it nothing is printed there.',
    }),
    copyrightHolder: footerNameSchema.default('').meta({
      description:
        'Who holds the copyright, such as "Example Bank Ltd". Printed at the bottom of each page after "©" and the year ' +
        'of generatedDate. Without it the name of the bank is printed there.',
    }),
  })
  .superRefine(
    ({ amount, currency }, context) => {
      if (countDecimals(amount) <= currencyDecimals[currency]) {
        return;
      }
      const message = `Must not have more than ${String(currencyDecimals[currency])} decimals, like every amount in ${currency}`;
      context.addIssue({ code: 'custom', path: ['amount'], message });
    },
    // Otherwise Zod skips the check when another field is wrong.
    { when: hasAmount },
  )
  .meta({
    title: 'Transaction Statement / Card Payment / 0001',
    description:
      'Input document of a one-page confirmation of a single card payment from a bank account. Everything that ' +
      'identifies the bank is a field. The amount is a string, so that it stays exact. Also checked, but not expressed ' +
      'in this JSON Schema: no text contains control characters other than tabs and line breaks, or broken Unicode ' +
      '(half of a surrogate pair), and the fields logo, qrImage, iban and amount have rules in their descriptions. Not ' +
      'reported: of a key that is written twice in one object, only the last value counts.',
  });

/** A validated input document. */
export type StatementInput = z.output<typeof statementInputSchema>;
