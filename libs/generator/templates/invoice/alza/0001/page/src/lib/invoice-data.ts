import { omitEmpty, readTypedNumber, toIsoDate } from '@generator/form';
import {
  type CurrencyCode,
  defaultSettings,
  type InvoiceDraft,
  type Settings,
  templateId,
} from '@generator/invoice-alza-0001-model';
import { formatTemplateId } from '@generator/shared';

/** The fields that an item may leave out, all empty. */
const emptyItem = { code: '', description: '', warranty: '', quantity: '', vatRate: '', unitPrice: '' };
const emptyErasureCode = { product: '', code: '' };
const emptyOffer = { product: '', service: '', price: '', availableUntil: '' };

/** An item as typed. */
export type ItemData = Readonly<typeof emptyItem>;

/** The code with which the data on one product can be erased, as typed. */
export type ErasureCodeData = Readonly<typeof emptyErasureCode>;

/** An offered service as typed. */
export type OfferData = Readonly<typeof emptyOffer>;

/** The fields that only an invoice has. */
const emptyBankFields = { bankName: '', iban: '', bic: '', bankAccount: '' };

/** The fields that only a credit note has. */
const emptyOriginalFields = { originalInvoiceNumber: '', originalInvoiceDate: '' };

/** The fields that a document may leave out, all empty. */
const emptyFields = {
  ...emptyBankFields,
  ...emptyOriginalFields,
  logo: '',
  documentNumber: '',
  sellerName: '',
  sellerAddress: '',
  sellerRegistrationNumber: '',
  sellerTaxNumber: '',
  sellerVatNumber: '',
  sellerWebsite: '',
  sellerContact: '',
  sellerPhone: '',
  issueDate: '',
  transactionDate: '',
  dueDate: '',
  receivedDate: '',
  paymentMethod: '',
  referenceNumber: '',
  customerName: '',
  customerStreet: '',
  customerPostalCode: '',
  customerCity: '',
  customerRegistrationNumber: '',
  customerTaxNumber: '',
  customerVatNumber: '',
  customerEmail: '',
  customerPhone: '',
  paymentNote: '',
  productIdentifiers: '',
  note: '',
  legalNote: '',
  offersNote: '',
  advertTitle: '',
  advertLogo: '',
  advertText: '',
  advertLink: '',
  stamp: '',
  terms: '',
  securityMark: '',
  printedBy: '',
  printedAt: '',
};

/** The fields of the form as typed; an empty field is an empty text. */
export type InvoiceData = Readonly<typeof emptyFields> & {
  readonly currency: CurrencyCode;
  readonly settings: Readonly<Settings>;
  readonly items: readonly ItemData[];
  readonly erasureCodes: readonly ErasureCodeData[];
  readonly offers: readonly OfferData[];
};

/** A new item. Each is an object of its own, by which the form tells the rows apart. */
export function createItem(): ItemData {
  return { ...emptyItem };
}

/** A new erasure code, also an object of its own. */
export function createErasureCode(): ErasureCodeData {
  return { ...emptyErasureCode };
}

/** A new offer, also an object of its own. */
export function createOffer(): OfferData {
  return { ...emptyOffer };
}

/** A new invoice, dated today. */
export function createInvoice(today: Date): InvoiceData {
  return {
    ...emptyFields,
    issueDate: toIsoDate(today),
    currency: 'HUF',
    settings: defaultSettings,
    items: [createItem()],
    erasureCodes: [],
    offers: [],
  };
}

/**
 * Writes the input document: without empty fields, with numbers in its own format, and without the fields that the form
 * hides for this kind of document.
 */
export function toDocument({ currency, settings, items, erasureCodes, offers, ...texts }: InvoiceData): InvoiceDraft {
  const hiddenFields = settings.kind === 'credit-note' ? emptyBankFields : emptyOriginalFields;
  return {
    template: formatTemplateId(templateId),
    currency,
    settings,
    ...omitEmpty({ ...texts, ...hiddenFields }),
    items: items.map(({ quantity, unitPrice, vatRate, ...itemTexts }) =>
      omitEmpty({
        ...itemTexts,
        quantity: readTypedNumber(quantity),
        unitPrice: readSignedNumber(unitPrice),
        vatRate: readTypedNumber(vatRate),
      }),
    ),
    ...(erasureCodes.length > 0 && { erasureCodes: erasureCodes.map((entry) => omitEmpty(entry)) }),
    ...(offers.length > 0 && {
      offers: offers.map(({ price, ...offerTexts }) => omitEmpty({ ...offerTexts, price: readTypedNumber(price) })),
    }),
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
  readonly settings?: Partial<InvoiceData['settings']>;
  readonly items?: readonly Partial<ItemData>[];
  readonly erasureCodes?: readonly Partial<ErasureCodeData>[];
  readonly offers?: readonly Partial<OfferData>[];
} & Partial<typeof emptyFields>;

/** Fills in the form from a saved document. What the document leaves out stays empty. */
export function fromDocument({
  template,
  settings,
  items = [],
  erasureCodes = [],
  offers = [],
  ...fields
}: SavedInvoice): InvoiceData {
  return {
    ...emptyFields,
    ...fields,
    settings: { ...defaultSettings, ...settings },
    items: items.map((item) => ({ ...emptyItem, ...item })),
    erasureCodes: erasureCodes.map((entry) => ({ ...emptyErasureCode, ...entry })),
    offers: offers.map((offer) => ({ ...emptyOffer, ...offer })),
  };
}
