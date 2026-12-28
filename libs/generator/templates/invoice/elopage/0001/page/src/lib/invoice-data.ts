import { omitEmpty, readTypedNumber, toIsoDate } from '@generator/form';
import {
  type CurrencyCode,
  type DateFormat,
  defaultSettings,
  type InvoiceDraft,
  type Language,
  templateId,
} from '@generator/invoice-elopage-0001-model';
import { formatTemplateId } from '@generator/shared';

/** The fields that an item may leave out, all empty. */
const emptyItem = {
  description: '',
  unitCost: '',
  quantity: '',
  productType: '',
  performanceDate: '',
  discount: '',
  discountCode: '',
};

/** An item as typed. */
export type ItemData = Readonly<typeof emptyItem>;

/** The fields that a document may leave out, all empty. */
const emptyFields = {
  logo: '',
  sellerName: '',
  sellerAddress: '',
  sellerEmail: '',
  sellerTaxNumber: '',
  sellerVatIds: '',
  resellerOf: '',
  resellerLogo: '',
  customerName: '',
  customerContact: '',
  customerEmail: '',
  customerAddress: '',
  customerVatId: '',
  customerId: '',
  invoiceNumber: '',
  issueDate: '',
  cancelledInvoiceNumber: '',
  cancelledInvoiceDate: '',
  taxRate: '',
  reverseChargeCountry: '',
  reverseChargeRate: '',
  reverseChargeAmount: '',
  reverseChargeNote: '',
  paymentDate: '',
  paymentTransactionId: '',
  paymentMethod: '',
  cardLastDigits: '',
  paymentRecipient: '',
  paymentIban: '',
  paymentBic: '',
  paymentUpdatedDate: '',
  paymentUpdatedTime: '',
};

/** Whether the document is an invoice or takes one back. */
export type InvoiceKind = 'invoice' | 'cancellation';

/** The fields of the form as typed; an empty field is an empty text. */
export type InvoiceData = Readonly<typeof emptyFields> & {
  readonly currency: CurrencyCode;
  readonly kind: InvoiceKind;
  readonly items: readonly ItemData[];
  readonly settings: { readonly language: Language; readonly dateFormat: DateFormat; readonly footer: boolean };
};

/** A new item; most are sold once. */
export function createItem(): ItemData {
  return { ...emptyItem, quantity: '1' };
}

/** A new invoice, dated today. */
export function createInvoice(today: Date): InvoiceData {
  return {
    ...emptyFields,
    issueDate: toIsoDate(today),
    currency: 'EUR',
    kind: 'invoice',
    items: [createItem()],
    settings: defaultSettings,
  };
}

/** Writes the input document: without empty fields, and with numbers in its own format. */
export function toDocument({
  currency,
  settings,
  kind,
  items,
  taxRate,
  reverseChargeRate,
  reverseChargeAmount,
  ...texts
}: InvoiceData): InvoiceDraft {
  return {
    template: formatTemplateId(templateId),
    currency,
    settings,
    kind,
    ...omitEmpty(texts),
    items: items.map((item) =>
      omitEmpty({
        ...item,
        unitCost: readTypedNumber(item.unitCost),
        quantity: readTypedNumber(item.quantity),
        discount: readTypedNumber(item.discount),
      }),
    ),
    ...omitEmpty({
      taxRate: readTypedNumber(taxRate),
      reverseChargeRate: readTypedNumber(reverseChargeRate),
      reverseChargeAmount: readTypedNumber(reverseChargeAmount),
    }),
  };
}

/** A document that the input schema accepts, as a file holds it: a field is there or not, but never undefined. */
export type SavedInvoice = Pick<InvoiceData, 'currency'> & {
  readonly template: string;
  readonly kind?: InvoiceKind;
  readonly items?: readonly Partial<ItemData>[];
  readonly settings?: Partial<InvoiceData['settings']>;
} & Partial<typeof emptyFields>;

/** Fills in the form from a saved document. What the document leaves out stays empty. */
export function fromDocument({
  template,
  kind = 'invoice',
  items = [],
  settings,
  ...fields
}: SavedInvoice): InvoiceData {
  return {
    ...emptyFields,
    ...fields,
    kind,
    items: items.map((item) => ({ ...emptyItem, ...item })),
    settings: { ...defaultSettings, ...settings },
  };
}
