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
  type BankInstructions,
  type CurrencyCode,
  defaultSettings,
  type InvoiceDraft,
  type Kind,
  type ReverseChargeNote,
  type Rounding,
} from '@generator/invoice-stripe-model';
import { formatTemplateId, type TemplateId } from '@generator/shared';

/** A name and what is printed beside it, as typed. */
export interface EntryData {
  readonly name: string;
  readonly value: string;
}

/** The texts that a document may leave out, all empty. */
const emptyFields = {
  accentColor: '',
  logo: '',
  invoiceNumber: '',
  issueDate: '',
  dueDate: '',
  receiptNumber: '',
  paidDate: '',
  paymentMethod: '',
  closingNote: '',
  sellerName: '',
  sellerHandle: '',
  sellerAddress: '',
  sellerPhone: '',
  sellerEmail: '',
  clientName: '',
  clientAddress: '',
  clientPhone: '',
  clientEmail: '',
  shipTo: '',
  memo: '',
  discountName: '',
  discount: '',
  taxName: '',
  taxRate: '',
  footer: '',
  accountHolder: '',
  bankName: '',
  routingNumber: '',
  accountNumber: '',
  swiftCode: '',
};

/** The lists of names and values. Every row is printed, so a new form has none. */
interface EntryLists {
  readonly customFields: readonly EntryData[];
  readonly sellerTaxIds: readonly EntryData[];
  readonly clientTaxIds: readonly EntryData[];
}

const emptyLists: EntryLists = { customFields: [], sellerTaxIds: [], clientTaxIds: [] };

/** The fields of the form as typed; an empty field is an empty text. */
export type InvoiceData = Readonly<typeof emptyFields> &
  EntryLists & {
    readonly currency: CurrencyCode;
    readonly items: readonly ItemData[];
    readonly reverseCharge: boolean;
    readonly settings: {
      readonly kind: Kind;
      readonly rounding: Rounding;
      readonly payOnline: boolean;
      readonly footerReference: boolean;
      readonly pricesExcludeTax: boolean;
      readonly reverseChargeNote: ReverseChargeNote;
      readonly bankInstructions: BankInstructions;
    };
  };

/** A new invoice, dated today. */
export function createInvoice(today: Date): InvoiceData {
  return {
    ...emptyFields,
    ...emptyLists,
    issueDate: toIsoDate(today),
    currency: 'USD',
    items: [createItem()],
    reverseCharge: false,
    settings: defaultSettings,
  };
}

/** Writes the input document: without empty fields and unused items, and with numbers in its own format. */
export function toDocument(
  templateId: TemplateId,
  {
    currency,
    settings,
    items,
    reverseCharge,
    customFields,
    sellerTaxIds,
    clientTaxIds,
    discount,
    taxRate,
    ...texts
  }: InvoiceData,
): InvoiceDraft {
  return {
    template: formatTemplateId(templateId),
    currency,
    settings,
    ...omitEmpty(texts),
    ...(customFields.length > 0 && { customFields: [...customFields] }),
    ...(sellerTaxIds.length > 0 && { sellerTaxIds: [...sellerTaxIds] }),
    ...(clientTaxIds.length > 0 && { clientTaxIds: [...clientTaxIds] }),
    items: toDocumentItems(items),
    ...omitEmpty({ discount: readTypedNumber(discount), taxRate: readTypedNumber(taxRate) }),
    ...(reverseCharge && { reverseCharge }),
  };
}

/** A document that the input schema accepts, as a file holds it: a field is there or not, but never undefined. */
export type SavedInvoice = Pick<InvoiceData, 'currency'> & {
  readonly template: string;
  readonly items?: readonly Partial<ItemData>[];
  readonly reverseCharge?: boolean;
  readonly settings?: Partial<InvoiceData['settings']>;
} & Partial<EntryLists> &
  Partial<typeof emptyFields>;

/** Fills in the form from a saved document. What the document leaves out stays empty. */
export function fromDocument({ template, settings, items, ...fields }: SavedInvoice): InvoiceData {
  return {
    ...emptyFields,
    ...emptyLists,
    reverseCharge: false,
    ...fields,
    items: fromDocumentItems(items),
    settings: { ...defaultSettings, ...settings },
  };
}
