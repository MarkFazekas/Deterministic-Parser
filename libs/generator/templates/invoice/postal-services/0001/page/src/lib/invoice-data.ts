import { omitEmpty, readTypedNumber, toIsoDate } from '@generator/form';
import { type CurrencyCode, type InvoiceDraft, templateId } from '@generator/invoice-postal-services-0001-model';
import { formatTemplateId } from '@generator/shared';

/** The fields that an item may leave out, all empty. */
const emptyItem = {
  articleNumber: '',
  description: '',
  unit: '',
  quantity: '',
  unitPrice: '',
  pricePer: '',
  vatRate: '',
};

/** The fields that a day may leave out, all empty. */
const emptyDay = { date: '', amount: '' };

/** The fields that a post office may leave out, all empty. */
const emptyOffice = { name: '', periodStart: '', periodEnd: '', grossAmount: '', reducedGrossAmount: '' };

/** An item as typed. */
export type ItemData = Readonly<typeof emptyItem>;

/** A day of a post office as typed. */
export type DayData = Readonly<typeof emptyDay>;

/** A post office as typed. */
export type OfficeData = Readonly<typeof emptyOffice> & { readonly days: readonly DayData[] };

/** The fields that a document may leave out, all empty. */
const emptyFields = {
  invoiceNumber: '',
  sellerName: '',
  sellerAddress: '',
  sellerAccount: '',
  sellerSwift: '',
  sellerIban: '',
  sellerTaxNumber: '',
  sellerGroupTaxNumber: '',
  sellerEuTaxNumber: '',
  issueDate: '',
  supplyDate: '',
  dueDate: '',
  paymentMethod: '',
  orderNumber: '',
  agreementNumber: '',
  identifier: '',
  contractNumber: '',
  mailingAddress: '',
  siteAddress: '',
  buyerName: '',
  buyerAddress: '',
  buyerCode: '',
  buyerTaxNumber: '',
  paymentNote: '',
  referenceNote: '',
  footer: '',
};

/** The fields of the form as typed; an empty field is an empty text. */
export type InvoiceData = Readonly<typeof emptyFields> & {
  readonly currency: CurrencyCode;
  readonly items: readonly ItemData[];
  readonly offices: readonly OfficeData[];
};

/** A new item. Each is an object of its own, by which the form tells the rows apart. */
export function createItem(): ItemData {
  return { ...emptyItem };
}

/** A new day, also an object of its own. */
export function createDay(): DayData {
  return { ...emptyDay };
}

/** A new post office with one day, also an object of its own. */
export function createOffice(): OfficeData {
  return { ...emptyOffice, days: [createDay()] };
}

/** A new invoice, dated today. */
export function createInvoice(today: Date): InvoiceData {
  return { ...emptyFields, issueDate: toIsoDate(today), currency: 'HUF', items: [createItem()], offices: [] };
}

/** Writes the input document: without empty fields, and with numbers in its own format. */
export function toDocument({ currency, items, offices, ...texts }: InvoiceData): InvoiceDraft {
  return {
    template: formatTemplateId(templateId),
    currency,
    ...omitEmpty(texts),
    items: items.map(({ quantity, unitPrice, pricePer, vatRate, ...itemTexts }) =>
      omitEmpty({
        ...itemTexts,
        quantity: readTypedNumber(quantity),
        unitPrice: readTypedNumber(unitPrice),
        pricePer: readTypedNumber(pricePer),
        vatRate: readTypedNumber(vatRate),
      }),
    ),
    offices: offices.map(({ days, grossAmount, reducedGrossAmount, ...officeTexts }) => ({
      ...omitEmpty({
        ...officeTexts,
        grossAmount: readTypedNumber(grossAmount),
        reducedGrossAmount: readTypedNumber(reducedGrossAmount),
      }),
      days: days.map(({ date, amount }) => omitEmpty({ date, amount: readTypedNumber(amount) })),
    })),
  };
}

/** A document that the input schema accepts, as a file holds it: a field is there or not, but never undefined. */
export type SavedInvoice = Pick<InvoiceData, 'currency'> & {
  readonly template: string;
  readonly items?: readonly Partial<ItemData>[];
  readonly offices?: readonly (Partial<typeof emptyOffice> & { readonly days?: readonly Partial<DayData>[] })[];
} & Partial<typeof emptyFields>;

/** Fills in the form from a saved document. What the document leaves out stays empty. */
export function fromDocument({ template, items = [], offices = [], ...fields }: SavedInvoice): InvoiceData {
  return {
    ...emptyFields,
    ...fields,
    items: items.map((item) => ({ ...emptyItem, ...item })),
    offices: offices.map(({ days = [], ...texts }) => ({
      ...emptyOffice,
      ...texts,
      days: days.map((day) => ({ ...emptyDay, ...day })),
    })),
  };
}
