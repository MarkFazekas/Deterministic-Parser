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
  type InvoiceKind,
  type Rounding,
  templateId,
} from '@generator/invoice-digistore24-0001-model';
import { formatTemplateId } from '@generator/shared';

/** The fields that a document may leave out, all empty. */
const emptyFields = {
  logo: '',
  sellerName: '',
  sellerAddress: '',
  sellerEmail: '',
  sellerTaxIds: '',
  sellerWebsite: '',
  clientName: '',
  clientAddress: '',
  invoiceNumber: '',
  issueDate: '',
  orderNumber: '',
  customerNumber: '',
  originalInvoiceNumber: '',
  discountCode: '',
  discount: '',
  discountRate: '',
  taxCountry: '',
  taxRate: '',
  serviceDate: '',
  taxNote: '',
  paymentConditions: '',
  paymentNote: '',
  notes: '',
};

/** The fields of the form as typed; an empty field is an empty text. */
export type InvoiceData = Readonly<typeof emptyFields> & {
  readonly currency: CurrencyCode;
  readonly items: readonly ItemData[];
  readonly settings: {
    readonly invoiceKind: InvoiceKind;
    readonly rounding: Rounding;
    readonly dateFormat: DateFormat;
  };
};

/** A new invoice, dated today. */
export function createInvoice(today: Date): InvoiceData {
  return {
    ...emptyFields,
    issueDate: toIsoDate(today),
    currency: 'USD',
    items: [createItem(true)],
    settings: defaultSettings,
  };
}

/** Writes the input document: without empty fields and unused items, and with numbers in its own format. */
export function toDocument(data: InvoiceData): InvoiceDraft {
  const { currency, settings, items, discount, discountRate, taxRate, originalInvoiceNumber, ...texts } = data;
  return {
    template: formatTemplateId(templateId),
    currency,
    settings,
    ...omitEmpty(texts),
    // The form hides this field, but keeps its text, while the kind is another one.
    ...omitEmpty({ originalInvoiceNumber: settings.invoiceKind === 'credit-note' ? originalInvoiceNumber : '' }),
    items: toDocumentItems(items),
    ...omitEmpty({
      discount: readTypedNumber(discount),
      discountRate: readTypedNumber(discountRate),
      taxRate: readTypedNumber(taxRate),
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
    items: fromDocumentItems(items, true),
    settings: { ...defaultSettings, ...settings },
  };
}
