import { omitEmpty, readTypedNumber, toIsoDate } from '@generator/form';
import {
  type CurrencyCode,
  defaultSettings,
  type InvoiceDraft,
  type Settings,
  templateId,
} from '@generator/invoice-szamlazz-hu-0001-model';
import { formatTemplateId } from '@generator/shared';

/** The fields that an item may leave out, all empty. */
const emptyItem = {
  description: '',
  note: '',
  quantity: '',
  unit: '',
  unitCost: '',
  vatRate: '',
  vatCode: '',
  vatCodeName: '',
  vat: '',
};

/** An item as typed. */
export type ItemData = Readonly<typeof emptyItem>;

/** The fields that a document may leave out, all empty. */
const emptyFields = {
  accentColor: '',
  logo: '',
  sellerName: '',
  sellerAddress: '',
  sellerTaxNumber: '',
  sellerMailingAddress: '',
  sellerPhone: '',
  bankName: '',
  bankAccount: '',
  documentNumber: '',
  referenceNumber: '',
  customerName: '',
  customerAddress: '',
  customerTaxNumber: '',
  paymentMethod: '',
  orderNumber: '',
  fulfilmentDate: '',
  issueDate: '',
  dueDate: '',
  comment: '',
  serviceNote: '',
  serviceLogo: '',
  serviceName: '',
  serviceSlogan: '',
};

/** The fields of the form as typed; an empty field is an empty text. */
export type InvoiceData = Readonly<typeof emptyFields> & {
  readonly currency: CurrencyCode;
  readonly items: readonly ItemData[];
  readonly settings: Readonly<Settings>;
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
    settings: defaultSettings,
  };
}

/** Writes the input document: without empty fields, and with numbers in its own format. */
export function toDocument({ currency, settings, items, ...texts }: InvoiceData): InvoiceDraft {
  return {
    template: formatTemplateId(templateId),
    currency,
    settings,
    ...omitEmpty(texts),
    items: items.map(({ quantity, unitCost, vatRate, vat, ...itemTexts }) =>
      omitEmpty({
        ...itemTexts,
        quantity: readSignedNumber(quantity),
        unitCost: readSignedNumber(unitCost),
        vatRate: readTypedNumber(vatRate),
        vat: readSignedNumber(vat),
      }),
    ),
  };
}

/** The shared reader knows no sign, and a comma may stand in a negative number too. */
function readSignedNumber(text: string): string {
  const number = text.trim();
  return number.startsWith('-') ? `-${readTypedNumber(number.slice(1))}` : readTypedNumber(number);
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
