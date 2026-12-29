import {
  createItem,
  fromDocumentItems,
  type ItemData,
  omitEmpty,
  readTypedNumber,
  toDocumentItems,
  toIsoDate,
} from '@generator/form';
import { type CurrencyCode, type InvoiceDraft, templateId } from '@generator/invoice-linkedin-0001-model';
import { formatTemplateId } from '@generator/shared';

/** The fields that a document may leave out, all empty. */
const emptyFields = {
  logo: '',
  sellerName: '',
  sellerAddress: '',
  sellerTaxId: '',
  effectiveDate: '',
  transactionId: '',
  invoiceNumber: '',
  customerEmail: '',
  transactionDate: '',
  billingFrequency: '',
  paymentMethod: '',
  customerName: '',
  customerLocation: '',
  customerTaxId: '',
  customerDetails: '',
  discountDescription: '',
  discount: '',
  taxRate: '',
  renewalPrice: '',
  offerEndDate: '',
};

/** The fields of the form as typed; an empty field is an empty text. */
export type InvoiceData = Readonly<typeof emptyFields> & {
  readonly currency: CurrencyCode;
  readonly items: readonly ItemData[];
};

/** A new invoice, paid today for a month from today. */
export function createInvoice(today: Date): InvoiceData {
  const date = toIsoDate(today);
  return {
    ...emptyFields,
    effectiveDate: date,
    transactionDate: date,
    billingFrequency: 'Monthly',
    currency: 'USD',
    items: [createItem()],
  };
}

/** Writes the input document: without empty fields and unused items, and with numbers in its own format. */
export function toDocument(invoice: InvoiceData): InvoiceDraft {
  const { currency, items, discount, taxRate, renewalPrice, ...texts } = invoice;
  return {
    template: formatTemplateId(templateId),
    currency,
    ...omitEmpty(texts),
    items: toDocumentItems(items),
    ...omitEmpty({
      discount: readTypedNumber(discount),
      taxRate: readTypedNumber(taxRate),
      renewalPrice: readTypedNumber(renewalPrice),
    }),
  };
}

/** A document that the input schema accepts, as a file holds it: a field is there or not, but never undefined. */
export type SavedInvoice = Pick<InvoiceData, 'currency'> & {
  readonly template: string;
  readonly items?: readonly Partial<ItemData>[];
} & Partial<typeof emptyFields>;

/** Fills in the form from a saved document. What the document leaves out stays empty. */
export function fromDocument({ template, currency, items, ...fields }: SavedInvoice): InvoiceData {
  return { ...emptyFields, ...fields, currency, items: fromDocumentItems(items) };
}
