import { omitEmpty, readTypedNumber, toIsoDate } from '@generator/form';
import { type CurrencyCode, type InvoiceDraft, templateId } from '@generator/invoice-yettel-0001-model';
import { formatTemplateId } from '@generator/shared';

/** The fields that an item may leave out, all empty. */
const emptyItem = {
  classification: '',
  description: '',
  periodStart: '',
  periodEnd: '',
  calls: '',
  quantity: '',
  unit: '',
  unitCost: '',
  vatRate: '',
};

/** The texts that a section may leave out, all empty. */
const emptySection = { phoneNumber: '', name: '' };

/** The fields that a payment may leave out, all empty. */
const emptyPayment = { date: '', amount: '' };

/** An item as typed. */
export type ItemData = Readonly<typeof emptyItem>;

/** A section as typed. */
export type SectionData = Readonly<typeof emptySection> & { readonly items: readonly ItemData[] };

/** A payment as typed. */
export type PaymentData = Readonly<typeof emptyPayment>;

/** The fields that a document may leave out, all empty. */
const emptyFields = {
  invoiceNumber: '',
  periodStart: '',
  periodEnd: '',
  issueDate: '',
  dueDate: '',
  supplyDate: '',
  paymentMethod: '',
  customerNumber: '',
  billingId: '',
  brandName: '',
  qrCode: '',
  logo: '',
  sellerName: '',
  sellerAddress: '',
  sellerTaxNumber: '',
  sellerAccount: '',
  sellerWebsite: '',
  sellerPhone: '',
  customerName: '',
  customerAddress: '',
  customerTaxNumber: '',
  payerName: '',
  payerAddress: '',
  directDebitId: '',
  notes: '',
  signatureNote: '',
  software: '',
  certificateLogo: '',
  certificateText: '',
  appendixNote: '',
  serviceNote: '',
  previousInvoiceNumber: '',
  previousInvoiceDate: '',
  previousBalance: '',
};

/** The fields of the form as typed; an empty field is an empty text. */
export type InvoiceData = Readonly<typeof emptyFields> & {
  readonly currency: CurrencyCode;
  readonly sections: readonly SectionData[];
  readonly payments: readonly PaymentData[];
};

/** A new item. Each is an object of its own, by which the form tells the rows apart. */
export function createItem(): ItemData {
  return { ...emptyItem };
}

/** A new section with one item, also an object of its own. */
export function createSection(): SectionData {
  return { ...emptySection, items: [createItem()] };
}

/** A new payment, also an object of its own. */
export function createPayment(): PaymentData {
  return { ...emptyPayment };
}

/** A new invoice, dated today. */
export function createInvoice(today: Date): InvoiceData {
  return {
    ...emptyFields,
    issueDate: toIsoDate(today),
    currency: 'HUF',
    sections: [createSection()],
    payments: [],
  };
}

/** Writes the input document: without empty fields, and with numbers in its own format. */
export function toDocument({ currency, sections, payments, previousBalance, ...texts }: InvoiceData): InvoiceDraft {
  return {
    template: formatTemplateId(templateId),
    currency,
    ...omitEmpty({ ...texts, previousBalance: readTypedNumber(previousBalance) }),
    sections: sections.map(({ items, ...sectionTexts }) => ({
      ...omitEmpty(sectionTexts),
      items: items.map(({ quantity, unitCost, vatRate, ...itemTexts }) =>
        omitEmpty({
          ...itemTexts,
          quantity: readTypedNumber(quantity),
          unitCost: readTypedNumber(unitCost),
          vatRate: readTypedNumber(vatRate),
        }),
      ),
    })),
    payments: payments.map(({ date, amount }) => omitEmpty({ date, amount: readTypedNumber(amount) })),
  };
}

/** A document that the input schema accepts, as a file holds it: a field is there or not, but never undefined. */
export type SavedInvoice = Pick<InvoiceData, 'currency'> & {
  readonly template: string;
  readonly sections?: readonly (Partial<typeof emptySection> & { readonly items?: readonly Partial<ItemData>[] })[];
  readonly payments?: readonly Partial<PaymentData>[];
} & Partial<typeof emptyFields>;

/** Fills in the form from a saved document. What the document leaves out stays empty. */
export function fromDocument({ template, sections = [], payments = [], ...fields }: SavedInvoice): InvoiceData {
  return {
    ...emptyFields,
    ...fields,
    sections: sections.map(({ items = [], ...texts }) => ({
      ...emptySection,
      ...texts,
      items: items.map((item) => ({ ...emptyItem, ...item })),
    })),
    payments: payments.map((payment) => ({ ...emptyPayment, ...payment })),
  };
}
