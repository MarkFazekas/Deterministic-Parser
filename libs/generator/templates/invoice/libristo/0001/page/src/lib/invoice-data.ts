import { omitEmpty, readTypedNumber, toIsoDate } from '@generator/form';
import {
  type CurrencyCode,
  defaultSettings,
  type InvoiceDraft,
  type Settings,
  templateId,
} from '@generator/invoice-libristo-0001-model';
import { formatTemplateId } from '@generator/shared';

/** The fields that an item may leave out, all empty. */
const emptyItem = { description: '', code: '', quantity: '', price: '' };

/** An item as typed. */
export type ItemData = Readonly<typeof emptyItem>;

/** The fields that a document may leave out, all empty. */
const emptyFields = {
  logo: '',
  invoiceNumber: '',
  orderNumber: '',
  issueDate: '',
  supplyDate: '',
  sellerName: '',
  sellerAddress: '',
  sellerCompanyNumber: '',
  sellerTaxNumber: '',
  sellerRegistration: '',
  buyerName: '',
  buyerAddress: '',
  buyerCompanyNumber: '',
  buyerTaxNumber: '',
  recipientName: '',
  recipientAddress: '',
  shareNote: '',
  shareTag: '',
  packingCode: '',
  carrierCode: '',
  shipping: '',
  shippingMethod: '',
  discount: '',
  vatCurrency: '',
  exchangeRate: '',
  vatNote: '',
  email: '',
  phone: '',
  website: '',
};

/** The fields of the form as typed; an empty field is an empty text. */
export type InvoiceData = Readonly<typeof emptyFields> & {
  readonly currency: CurrencyCode;
  readonly settings: Readonly<Settings>;
  readonly items: readonly ItemData[];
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
    currency: 'HUF',
    settings: defaultSettings,
    items: [createItem()],
  };
}

/**
 * Writes the input document: without empty fields, with numbers in its own format, and in an order without what the
 * form hides there.
 */
export function toDocument({ currency, settings, items, ...fields }: InvoiceData): InvoiceDraft {
  const { invoiceNumber, supplyDate, vatCurrency, exchangeRate, vatNote, ...others } = fields;
  return {
    template: formatTemplateId(templateId),
    currency,
    settings,
    ...omitEmpty({
      ...others,
      shipping: readTypedNumber(fields.shipping),
      discount: readTypedNumber(fields.discount),
      ...(settings.kind === 'invoice' && {
        invoiceNumber,
        supplyDate,
        vatCurrency: vatCurrency.trim().toUpperCase() as CurrencyCode, // The model checks what was typed.
        exchangeRate: readTypedNumber(exchangeRate),
        vatNote,
      }),
    }),
    items: items.map((item) =>
      omitEmpty({ ...item, quantity: readTypedNumber(item.quantity), price: readTypedNumber(item.price) }),
    ),
  };
}

/** A document that the input schema accepts, as a file holds it: a field is there or not, but never undefined. */
export type SavedInvoice = Pick<InvoiceData, 'currency'> & {
  readonly template: string;
  readonly settings?: Partial<InvoiceData['settings']>;
  readonly items?: readonly Partial<ItemData>[];
} & Partial<typeof emptyFields>;

/** Fills in the form from a saved document. What the document leaves out stays empty. */
export function fromDocument({ template, settings, items = [], ...fields }: SavedInvoice): InvoiceData {
  return {
    ...emptyFields,
    ...fields,
    settings: { ...defaultSettings, ...settings },
    items: items.map((item) => ({ ...emptyItem, ...item })),
  };
}
