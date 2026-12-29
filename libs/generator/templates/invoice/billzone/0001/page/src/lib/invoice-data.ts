import { omitEmpty, readTypedNumber, toIsoDate } from '@generator/form';
import { type CurrencyCode, type InvoiceDraft, templateId } from '@generator/invoice-billzone-0001-model';
import { formatTemplateId } from '@generator/shared';

/** The fields that an item may leave out, all empty. */
const emptyItem = {
  description: '',
  unit: '',
  quantity: '',
  unitCost: '',
  vatRate: '',
  vatCode: '',
};

/** An item as typed. */
export type ItemData = Readonly<typeof emptyItem>;

/** The fields that a document may leave out, all empty. */
const emptyFields = {
  logo: '',
  sellerName: '',
  sellerAddress: '',
  sellerWebsite: '',
  sellerTaxNumber: '',
  sellerEuVatNumber: '',
  paymentMethod: '',
  bankName: '',
  bankAccount: '',
  iban: '',
  swiftCode: '',
  customerName: '',
  customerAddress: '',
  customerTaxNumber: '',
  customerEuVatNumber: '',
  partnerCode: '',
  invoiceNumber: '',
  issueDate: '',
  fulfilmentDate: '',
  dueDate: '',
  comment: '',
  serviceName: '',
  serviceVersion: '',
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
  return {
    ...emptyFields,
    issueDate: toIsoDate(today),
    currency: 'HUF',
    items: [createItem()],
  };
}

/** Writes the input document: without empty fields, and with numbers in its own format. */
export function toDocument({ currency, items, ...texts }: InvoiceData): InvoiceDraft {
  return {
    template: formatTemplateId(templateId),
    currency,
    ...omitEmpty(texts),
    items: items.map(({ quantity, unitCost, vatRate, ...itemTexts }) =>
      omitEmpty({
        ...itemTexts,
        quantity: readTypedNumber(quantity),
        unitCost: readTypedNumber(unitCost),
        vatRate: readTypedNumber(vatRate),
      }),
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
  return {
    ...emptyFields,
    ...fields,
    items: items.map((item) => ({ ...emptyItem, ...item })),
  };
}
