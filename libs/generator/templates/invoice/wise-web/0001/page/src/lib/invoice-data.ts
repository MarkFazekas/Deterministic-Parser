import {
  createItem,
  fromDocumentItems,
  type ItemData,
  omitEmpty,
  readTypedNumber,
  toDocumentItems,
  toIsoDate,
} from '@generator/form';
import {
  type CurrencyCode,
  type DateFormat,
  defaultSettings,
  type InvoiceDraft,
  type Rounding,
  templateId,
} from '@generator/invoice-wise-web-0001-model';
import { formatTemplateId } from '@generator/shared';

/** The fields of the form as typed; an empty field is an empty text. */
export interface InvoiceData {
  readonly logo: string;
  readonly invoiceNumber: string;
  readonly purchaseOrder: string;
  readonly issueDate: string;
  readonly dueDate: string;
  readonly currency: CurrencyCode;
  readonly companyDetails: string;
  readonly billTo: string;
  readonly items: readonly ItemData[];
  readonly discount: string;
  readonly taxRate: string;
  readonly shipping: string;
  readonly terms: string;
  readonly bankDetails: string;
  readonly settings: { readonly rounding: Rounding; readonly dateFormat: DateFormat };
}

const paymentDays = 15;

/** The fields that a document may leave out, all empty. */
const emptyFields = {
  logo: '',
  invoiceNumber: '',
  purchaseOrder: '',
  issueDate: '',
  dueDate: '',
  companyDetails: '',
  billTo: '',
  discount: '',
  taxRate: '',
  shipping: '',
  terms: '',
  bankDetails: '',
};

/** A new invoice, dated today and due 15 days later. */
export function createInvoice(today: Date): InvoiceData {
  const dueDay = new Date(today.getFullYear(), today.getMonth(), today.getDate() + paymentDays);
  return {
    ...emptyFields,
    issueDate: toIsoDate(today),
    dueDate: toIsoDate(dueDay),
    currency: 'USD',
    items: [createItem()],
    settings: defaultSettings,
  };
}

/** Writes the input document: without empty fields and unused items, and with numbers in its own format. */
export function toDocument({ currency, settings, items, ...fields }: InvoiceData): InvoiceDraft {
  const { discount, taxRate, shipping, ...texts } = fields;
  return {
    template: formatTemplateId(templateId),
    currency,
    settings,
    ...omitEmpty(texts),
    items: toDocumentItems(items),
    ...omitEmpty({
      discount: readTypedNumber(discount),
      taxRate: readTypedNumber(taxRate),
      shipping: readTypedNumber(shipping),
    }),
  };
}

/** A document that the input schema accepts, as a file holds it: a field is there or not, but never undefined. */
export type SavedInvoice = Pick<InvoiceData, 'currency'> & {
  readonly template: string;
  readonly items?: readonly Partial<ItemData>[];
  readonly settings?: Partial<InvoiceData['settings']>;
} & Partial<typeof emptyFields>;

/** Fills in the form from a saved document. What the document leaves out stays empty. */
export function fromDocument({ template, currency, settings, items, ...fields }: SavedInvoice): InvoiceData {
  return {
    ...emptyFields,
    ...fields,
    currency,
    items: fromDocumentItems(items),
    settings: { ...defaultSettings, ...settings },
  };
}
