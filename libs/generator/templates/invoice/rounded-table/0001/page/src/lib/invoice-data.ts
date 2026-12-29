import { omitEmpty, readTypedNumber, toIsoDate } from '@generator/form';
import {
  type CurrencyCode,
  defaultSettings,
  type InvoiceDraft,
  type InvoiceKind,
  templateId,
} from '@generator/invoice-rounded-table-0001-model';
import { formatTemplateId } from '@generator/shared';

/** The fields that an item may leave out, all empty. */
const emptyItem = { description: '', unitCost: '', quantity: '', tax: '' };

/** An item as typed. */
export type ItemData = Readonly<typeof emptyItem>;

/** The fields that a document may leave out, all empty. */
const emptyFields = {
  logo: '',
  customerName: '',
  customerAddress: '',
  customerEmail: '',
  customerPhone: '',
  recipientName: '',
  recipientAddress: '',
  recipientEmail: '',
  recipientPhone: '',
  orderNumber: '',
  invoiceNumber: '',
  issueDate: '',
  orderDate: '',
  paymentMethod: '',
  shippingMethod: '',
  originalInvoiceNumber: '',
  shipping: '',
  taxRate: '',
  sellerName: '',
  sellerAddress: '',
  sellerWebsite: '',
  sellerEmail: '',
  sellerNumbers: '',
};

/** The fields of the form as typed; an empty field is an empty text. */
export type InvoiceData = Readonly<typeof emptyFields> & {
  readonly currency: CurrencyCode;
  readonly items: readonly ItemData[];
  readonly settings: { readonly invoiceKind: InvoiceKind };
};

/** A new item. Each is an object of its own, by which the form tells the rows apart. */
export function createItem(): ItemData {
  return { ...emptyItem };
}

/** A new invoice, dated today. */
export function createInvoice(today: Date): InvoiceData {
  return {
    ...emptyFields,
    issueDate: toIsoDate(today),
    currency: 'EUR',
    items: [createItem()],
    settings: defaultSettings,
  };
}

/** Writes the input document: without empty fields, and with numbers in its own format. */
export function toDocument(data: InvoiceData): InvoiceDraft {
  const { currency, settings, items, shipping, taxRate, originalInvoiceNumber, ...texts } = data;
  // The form hides the fields of a credit invoice, but keeps what was typed, while the kind is another one.
  const isCredit = settings.invoiceKind === 'credit-invoice';
  return {
    template: formatTemplateId(templateId),
    currency,
    settings,
    ...omitEmpty({ ...texts, originalInvoiceNumber: isCredit ? originalInvoiceNumber : '' }),
    items: items.map(({ tax, unitCost, quantity, description }) =>
      omitEmpty({
        description,
        quantity: readTypedNumber(quantity),
        unitCost: readTypedNumber(unitCost),
        tax: isCredit ? readTypedNumber(tax) : '',
      }),
    ),
    ...omitEmpty({ shipping: readTypedNumber(shipping), taxRate: readTypedNumber(taxRate) }),
  };
}

/** A document that the input schema accepts, as a file holds it: a field is there or not, but never undefined. */
export type SavedInvoice = Pick<InvoiceData, 'currency'> & {
  readonly template: string;
  readonly items?: readonly Partial<ItemData>[];
  readonly settings?: Partial<InvoiceData['settings']>;
} & Partial<typeof emptyFields>;

/** Fills in the form from a saved document. What the document leaves out stays empty. */
export function fromDocument({ template, items = [], settings, ...fields }: SavedInvoice): InvoiceData {
  return {
    ...emptyFields,
    ...fields,
    items: items.map((item) => ({ ...emptyItem, ...item })),
    settings: { ...defaultSettings, ...settings },
  };
}
