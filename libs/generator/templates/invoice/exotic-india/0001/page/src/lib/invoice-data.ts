import {
  createItem,
  fromDocumentItems,
  type ItemData,
  omitEmpty,
  readTypedNumber,
  toDocumentItems,
  toIsoDate,
} from '@generator/form';
import { type CurrencyCode, type InvoiceDraft, templateId } from '@generator/invoice-exotic-india-0001-model';
import { formatTemplateId } from '@generator/shared';

/** The fields that a document may leave out, all empty. */
const emptyFields = {
  logo: '',
  clientName: '',
  invoiceNumber: '',
  issueDate: '',
  discount: '',
  sellerAddress: '',
  billingAddress: '',
};

/** The fields of the form as typed; an empty field is an empty text. */
export type InvoiceData = Readonly<typeof emptyFields> & {
  readonly currency: CurrencyCode;
  readonly items: readonly ItemData[];
};

/** A new invoice, dated today. */
export function createInvoice(today: Date): InvoiceData {
  return { ...emptyFields, issueDate: toIsoDate(today), currency: 'USD', items: [createItem()] };
}

/** Writes the input document: without empty fields and unused items, and with numbers in its own format. */
export function toDocument({ currency, items, discount, ...texts }: InvoiceData): InvoiceDraft {
  return {
    template: formatTemplateId(templateId),
    currency,
    ...omitEmpty({ ...texts, discount: readTypedNumber(discount) }),
    items: toDocumentItems(items),
  };
}

/** A document that the input schema accepts, as a file holds it: a field is there or not, but never undefined. */
export type SavedInvoice = Pick<InvoiceData, 'currency'> & {
  readonly template: string;
  readonly items?: readonly Partial<ItemData>[];
} & Partial<typeof emptyFields>;

/** Fills in the form from a saved document. What the document leaves out stays empty. */
export function fromDocument({ template, items, ...fields }: SavedInvoice): InvoiceData {
  return { ...emptyFields, ...fields, items: fromDocumentItems(items) };
}
