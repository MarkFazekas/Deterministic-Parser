import { type FieldProblem, formatTemplateId, type TemplateId } from '@generator/shared';
import { dateSchema, logoSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { barcodeText } from './barcode';
import { currencyCodes } from './currency';
import { erasureCodeSchema, itemSchema, offerSchema } from './entries';
import { defaultSettings, settingsSchema } from './settings';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'alza', version: '0001' };

const imageRule =
  'a PNG or JPEG file as a data URL, "data:image/png;base64,..." or "data:image/jpeg;base64,...". Also checked, but ' +
  'not expressed in this JSON Schema: the Base64 has padding and no line breaks, the file is complete and of the type ' +
  'that the URL names, has at most 5 MB, and is 1 to 5000 pixels wide and high.';
const alsoChecked = 'Also checked, but not expressed in this JSON Schema: ';
const onlyInvoice = `${alsoChecked}only an invoice can have it.`;
const onlyCredit = `${alsoChecked}only a credit note can have it.`;
const inSellerDetails = 'in the paragraph below the name of the seller. Without it this part is left out.';

/** Every field of the input document, before the checks that need more than one of them. */
export const fieldsSchema = z.strictObject({
  template: z
    .literal(formatTemplateId(templateId))
    .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
  currency: z.enum(currencyCodes, { error: 'Must be the code of an active currency, such as "HUF"' }).meta({
    description:
      'ISO 4217 code of the currency of every amount, such as "HUF", printed behind the totals and in the bank ' +
      'account. It decides the number of decimals. In HUF, the amount to pay is rounded to whole tens, and "Rounding:" ' +
      'prints the difference; in every other currency it is 0.',
  }),
  settings: settingsSchema.default(defaultSettings).meta({
    description: 'What the document is for. A setting that is left out keeps its default.',
  }),
  logo: logoSchema.optional().meta({
    description:
      'Logo of the seller, printed at the top left in a space 124.7 points wide and 34 high, which it fills as far as ' +
      `its proportions allow: ${imageRule} Without it the space stays empty.`,
  }),
  documentNumber: z
    .string({ error: 'Must be text in quotes' })
    .regex(barcodeText, {
      error:
        'Must have only capital letters A to Z, digits, spaces and - . $ / + %, because it is printed as a barcode',
    })
    .max(20, { error: 'Must have at most 20 characters, because it is printed as a barcode' })
    .default('')
    .meta({
      description:
        'Number that identifies the document, such as "BIRD-27-0417", printed in the title and as a barcode of the type ' +
        'Code 39 at the top right. Also part of the title of the PDF. It can have capital letters from A to Z, digits, ' +
        'spaces and - . $ / + %. Without it neither is printed.',
    }),
  sellerName: textSchema.default('').meta({
    description:
      'Name of the seller, such as "Brightwater Birdhouses", printed in bold after "Seller:". Also part of the title of ' +
      'the PDF. Without it only the label is printed.',
  }),
  sellerAddress: textSchema.default('').meta({
    description: `Address of the seller in one line, such as "14 Example Street, 00014 Sample City", printed first ${inSellerDetails}`,
  }),
  sellerRegistrationNumber: textSchema.default('').meta({
    description: `Number of the seller in the company register, such as "0000000014", printed after "Reg. no.:" ${inSellerDetails}`,
  }),
  sellerTaxNumber: textSchema.default('').meta({
    description: `Tax number of the seller, such as "00000014-0-00", printed after "Tax no.:" ${inSellerDetails}`,
  }),
  sellerVatNumber: textSchema.default('').meta({
    description: `VAT number of the seller within the European Union, such as "EX00000014", printed after "Community VAT no.:" ${inSellerDetails}`,
  }),
  sellerWebsite: textSchema.default('').meta({
    description: `Website of the seller, such as "birds.example.com", printed after "Web:" ${inSellerDetails}`,
  }),
  sellerContact: textSchema.default('').meta({
    description: `Page or address for questions, such as "birds.example.com/ask", printed after "Contact:" ${inSellerDetails}`,
  }),
  sellerPhone: textSchema.default('').meta({
    description: `Phone number of the seller, such as "+000000000014", printed after "Phone:" ${inSellerDetails}`,
  }),
  issueDate: dateSchema.optional().meta({
    description:
      'Day of the document, as YYYY-MM-DD. "2027-03-09" is printed as "2027.03.09" after "Date of issue:". Without it ' +
      'only the label is printed; today is never filled in.',
  }),
  transactionDate: dateSchema.optional().meta({
    description:
      'Day of the sale, as YYYY-MM-DD, printed after "Transaction:" like issueDate. Without it only the label is printed.',
  }),
  dueDate: dateSchema.optional().meta({
    description:
      'Last day for the payment, as YYYY-MM-DD, printed after "Payment due:" like issueDate. Without it only the label ' +
      'is printed.',
  }),
  receivedDate: dateSchema.optional().meta({
    description:
      'Day on which the customer received the goods, as YYYY-MM-DD, printed after "Goods received on" like issueDate. ' +
      'Without it only the label is printed.',
  }),
  paymentMethod: textSchema.default('').meta({
    description:
      'How the customer pays, such as "Cash at the counter", printed after "Payment method:". Without it only the label ' +
      'is printed.',
  }),
  bankName: textSchema.default('').meta({
    description: `Bank of the seller, such as "Example Bank (fictional)", printed after "Bank:". Without it the line is not printed. ${onlyInvoice}`,
  }),
  iban: textSchema.default('').meta({
    description: `IBAN of the seller, such as "EX00000000000014", printed after "IBAN:". Without it the line is not printed. ${onlyInvoice}`,
  }),
  bic: textSchema.default('').meta({
    description: `BIC of the bank, such as "EXAMPLE0", printed after "BIC/SWIFT code:". Without it the line is not printed. ${onlyInvoice}`,
  }),
  bankAccount: textSchema.default('').meta({
    description: `Account number of the seller, such as "00000000-00000014", printed after "Account number:". Without it the line is not printed. ${onlyInvoice}`,
  }),
  originalInvoiceNumber: textSchema.default('').meta({
    description: `Number of the invoice that a credit note corrects, such as "BIRD-27-0398", printed after "Invoice:". Without it only the label is printed. ${onlyCredit}`,
  }),
  originalInvoiceDate: dateSchema.optional().meta({
    description:
      'Day of the invoice that a credit note corrects, as YYYY-MM-DD. As in the original, it is printed in another way ' +
      `than the other dates: "2027-03-09" as "09.03.2027". Without it only the label is printed. ${onlyCredit}`,
  }),
  referenceNumber: textSchema.default('').meta({
    description:
      'Number that the payment refers to, such as "20417", printed after "Reference no.:". Without it only the label ' +
      'is printed.',
  }),
  customerName: textSchema.default('').meta({
    description:
      'Name of the customer, such as "Northfield Ltd.", printed in bold below "Customer:". Without it the line is not printed.',
  }),
  customerStreet: textSchema.default('').meta({
    description:
      'Street and number of the customer, such as "240 Sample Avenue". A line break (\\n) starts a new line. ' +
      'Without it the line is not printed.',
  }),
  customerPostalCode: textSchema.default('').meta({
    description:
      'Postal code of the customer, such as "00200", printed before the city. Without it its place stays empty.',
  }),
  customerCity: textSchema.default('').meta({
    description: 'City of the customer, such as "Test Springs". Without it its place stays empty.',
  }),
  customerRegistrationNumber: textSchema.default('').meta({
    description:
      'Number of the customer in the company register, such as "0000000200", printed after "Reg. no.:". Without it only ' +
      'the label is printed.',
  }),
  customerTaxNumber: textSchema.default('').meta({
    description:
      'Tax number of the customer, such as "00000200-0-00", printed after "Tax no.:". Without it the label is not ' +
      'printed either, as for a private person.',
  }),
  customerVatNumber: textSchema.default('').meta({
    description:
      'VAT number of the customer, such as "EX00000200", printed after "VAT reg. no.:". Without it the label is not ' +
      'printed either.',
  }),
  customerEmail: textSchema.default('').meta({
    description:
      'E-mail address of the customer, such as "orders@example.com", printed after "E-mail:". Without it the line stays empty.',
  }),
  customerPhone: textSchema.default('').meta({
    description:
      'Phone number of the customer, such as "+000000000200", printed after "Phone:". Without it the line stays empty.',
  }),
  items: z
    .array(itemSchema, { error: 'Must be a list of items in square brackets' })
    .default([])
    .meta({
      description:
        'What is sold, one table row for each item, in this order. A discount is an item with a negative unitPrice. ' +
        'Without items only the header of the table and the totals are printed.',
    }),
  paymentNote: textSchema.default('').meta({
    description:
      'What the customer has to know about the payment, such as "Paid in cash.", printed in large bold letters below the ' +
      'totals. Without it its space stays empty.',
  }),
  erasureCodes: z
    .array(erasureCodeSchema, { error: 'Must be a list of codes in square brackets' })
    .default([])
    .meta({
      description:
        'Codes with which the customer can have the data on a product erased, printed between two lines below "Erasure ' +
        'code(s):". Without them the block is not printed.',
    }),
  productIdentifiers: textSchema.default('').meta({
    description:
      'What identifies the single products, such as their serial numbers, in one line for each: "BT204: 000014, ' +
      'Example Carpentry\\nBT310: 000015". Printed between two lines below "Product identifier:". Without it the block ' +
      'is not printed.',
  }),
  note: textSchema.default('').meta({
    description:
      'Note below the products, such as "Assembly plans: birds.example.com/plans.". Without it the line is not printed.',
  }),
  legalNote: textSchema.default('').meta({
    description:
      'Second note, printed in italics below the first one, such as "Prices include the fee for old wood.". Without it ' +
      'the line is not printed.',
  }),
  offers: z
    .array(offerSchema, { error: 'Must be a list of offers in square brackets' })
    .default([])
    .meta({
      description:
        'Services that the customer can still buy, below the title "Services that you forgot to buy". They stay together ' +
        'on one page. Without them the block is not printed.',
    }),
  offersNote: textSchema.default('').meta({
    description:
      'Note in the middle below the offers, such as "Ask us before you buy.". Without it nothing is printed. ' +
      `${alsoChecked}it needs offers.`,
  }),
  advertTitle: textSchema.default('').meta({
    description:
      'Title of the advertisement below the offers, such as "Bird friends", printed in very small letters within its upper ' +
      'line. Without any field of the advertisement, it is not printed.',
  }),
  advertLogo: logoSchema.optional().meta({
    description:
      'Picture at the left of the advertisement, at most 104.9 points wide and 17 high: ' +
      `${imageRule} Without it the space stays empty.`,
  }),
  advertText: textSchema.default('').meta({
    description:
      'Text of the advertisement, such as "Do you count birds? We meet every spring.". Without it the line is not printed.',
  }),
  advertLink: textSchema.default('').meta({
    description:
      'Address below the text of the advertisement, such as "birds.example.com/friends", printed underlined. It is no link ' +
      'in the PDF. Without it the line is not printed.',
  }),
  stamp: logoSchema.optional().meta({
    description:
      'Picture of a company stamp, printed below everything else at the left, at most 150 points wide and 51.9 high: ' +
      `${imageRule} Without it nothing is printed.`,
  }),
  terms: textSchema.default('').meta({
    description:
      'Terms of the seller, printed in italics at the end, on a new page if they do not fit below the rest. A line ' +
      'break (\\n) starts a new line, and an empty line stays empty. Without them nothing is printed.',
  }),
  securityMark: textSchema.default('').meta({
    description:
      'Characters by which the seller recognises the document, such as "SAMPLE0MARK0014", printed at the bottom left of ' +
      'every page below "Security mark". Keep it to 60 characters: a third line would cover the text above. Without it ' +
      'only the label is printed.',
  }),
  printedBy: textSchema.default('').meta({
    description:
      'Program that printed the document, such as "Nest Printer 3", printed at the bottom right of every page after ' +
      '"Printed by:". Without it and printedAt the label is not printed either.',
  }),
  printedAt: textSchema.default('').meta({
    description:
      'Moment of printing as it is to be printed, such as "9.3.2027 14:05:33", after printedBy. Without it nothing is printed.',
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
    title: 'Invoice / Alza / 0001',
    description:
      'Input document of the invoice or credit note that a large web shop sends for its goods, as of 2026, printed on A4 ' +
      'with English labels. Everything that identifies the shop is a field. Prices include value added tax: the net ' +
      'amount of a row is rounded half away from zero to the decimals of the currency, and the tax is the rest. Numbers ' +
      'are strings, so that they stay exact. Also checked, but not expressed in this JSON Schema: no text contains ' +
      'control characters other than tabs and line breaks, or broken Unicode (half of a surrogate pair), and the fields ' +
      'whose descriptions say so have rules that need more than one field. Those are checked only once all fields are ' +
      'valid by themselves. Not reported: of a key that is written twice in one object, only the last value counts.',
  });

/** A validated input document, with a default for each setting, text, number and list that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;

/** Finds the values that do not fit the kind of the document or each other. */
export function findProblems(input: InvoiceInput): FieldProblem[] {
  const isCredit = input.settings.kind === 'credit-note';
  const foreignFields = isCredit
    ? (['bankName', 'iban', 'bic', 'bankAccount'] as const)
    : (['originalInvoiceNumber', 'originalInvoiceDate'] as const);
  const problems = foreignFields
    .filter((field) => isFilled(input[field]))
    .map((field) => ({
      path: [field],
      message: `Must be left out: only ${isCredit ? 'an invoice' : 'a credit note'} can have it`,
    }));
  const hasLooseNote = isFilled(input.offersNote) && input.offers.length === 0;
  return hasLooseNote ? [...problems, { path: ['offersNote'], message: 'Must be left out without offers' }] : problems;
}

function isFilled(text = ''): boolean {
  return text.trim() !== '';
}
