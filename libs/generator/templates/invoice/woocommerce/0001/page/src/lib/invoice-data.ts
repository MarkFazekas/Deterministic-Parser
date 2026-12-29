import { omitEmpty, readTypedNumber, toIsoDate } from '@generator/form';
import { type CurrencyCode, type InvoiceDraft, templateId } from '@generator/invoice-woocommerce-0001-model';
import { formatTemplateId } from '@generator/shared';

/** The fields that an item may leave out, all empty. */
const emptyItem = { description: '', quantity: '', price: '' };

/** An item as typed. */
export type ItemData = Readonly<typeof emptyItem>;

/** The fields that a document may leave out, all empty. */
const emptyFields = {
  logo: '',
  sellerName: '',
  sellerAddress: '',
  customerName: '',
  customerAddress: '',
  customerTaxNumber: '',
  customerCountry: '',
  customerEmail: '',
  invoiceNumber: '',
  issueDate: '',
  orderNumber: '',
  orderDate: '',
  paymentMethod: '',
  footerHeading: '',
  footerText: '',
};

/** The fields of the form as typed; an empty field is an empty text. */
export type InvoiceData = Readonly<typeof emptyFields> & {
  readonly currency: CurrencyCode;
  readonly items: readonly ItemData[];
};

/** A new item. Each is an object of its own, by which the form tells the rows apart. */
export function createItem(): ItemData {
  return { ...emptyItem };
}

/** A new invoice, dated today. */
export function createInvoice(today: Date): InvoiceData {
  return { ...emptyFields, issueDate: toIsoDate(today), currency: 'USD', items: [createItem()] };
}

/** Writes the input document: without empty fields, and with numbers in its own format. */
export function toDocument({ currency, items, ...texts }: InvoiceData): InvoiceDraft {
  return {
    template: formatTemplateId(templateId),
    currency,
    ...omitEmpty(texts),
    items: items.map((item) =>
      omitEmpty({ ...item, quantity: readTypedNumber(item.quantity), price: readTypedNumber(item.price) }),
    ),
  };
}

/** A document that the input schema accepts, as a file holds it: a field is there or not, but never undefined. */
export type SavedInvoice = Pick<InvoiceData, 'currency'> & {
  readonly template: string;
  readonly items?: readonly Partial<ItemData>[];
} & Partial<typeof emptyFields>;

/** Fills in the form from a saved document. What the document leaves out stays empty. */
export function fromDocument({ template, items = [], ...fields }: SavedInvoice): InvoiceData {
  return { ...emptyFields, ...fields, items: items.map((item) => ({ ...emptyItem, ...item })) };
}
