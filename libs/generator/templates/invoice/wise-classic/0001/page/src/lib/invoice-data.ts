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
} from '@generator/invoice-wise-classic-0001-model';
import { formatTemplateId } from '@generator/shared';

/** The fields that a document may leave out, all empty. */
const emptyFields = {
  logo: '',
  sellerName: '',
  sellerAddress: '',
  sellerPhone: '',
  sellerEmail: '',
  sellerWebsite: '',
  clientName: '',
  clientAddress: '',
  clientPhone: '',
  invoiceNumber: '',
  issueDate: '',
  discount: '',
  taxRate: '',
  terms: '',
  accountHolder: '',
  accountNumber: '',
  abaRoutingNumber: '',
  wireRoutingNumber: '',
  otherBankDetails: '',
};

/** The fields of the form as typed; an empty field is an empty text. */
export type InvoiceData = Readonly<typeof emptyFields> & {
  readonly currency: CurrencyCode;
  readonly items: readonly ItemData[];
  readonly settings: { readonly rounding: Rounding; readonly dateFormat: DateFormat; readonly banner: boolean };
};

/** A new invoice, dated today. */
export function createInvoice(today: Date): InvoiceData {
  return {
    ...emptyFields,
    issueDate: toIsoDate(today),
    currency: 'USD',
    items: [createItem()],
    settings: defaultSettings,
  };
}

/** Writes the input document: without empty fields and unused items, and with numbers in its own format. */
export function toDocument({ currency, settings, items, discount, taxRate, ...texts }: InvoiceData): InvoiceDraft {
  return {
    template: formatTemplateId(templateId),
    currency,
    settings,
    ...omitEmpty(texts),
    items: toDocumentItems(items),
    ...omitEmpty({ discount: readTypedNumber(discount), taxRate: readTypedNumber(taxRate) }),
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
