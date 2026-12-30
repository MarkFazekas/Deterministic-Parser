import { omitEmpty, readTypedNumber, toIsoDate } from '@generator/form';
import { type CurrencyCode, type InvoiceDraft, templateId } from '@generator/invoice-dhl-duty-0001-model';
import { formatTemplateId } from '@generator/shared';

/** The fields that an item may leave out, all empty. */
const emptyItem = {
  description: '',
  unitCost: '',
  quantity: '',
  vatRate: '',
  vatCode: '',
  vatCodeName: '',
};

/** An item as typed. */
export type ItemData = Readonly<typeof emptyItem>;

/** The fields that a document may leave out, all empty. */
const emptyFields = {
  logo: '',
  invoiceNumber: '',
  waybillNumber: '',
  partnerCode: '',
  issueDate: '',
  dueDate: '',
  supplyDate: '',
  sellerName: '',
  sellerTaxNumber: '',
  sellerAddress: '',
  sellerWebsite: '',
  consigneeName: '',
  consigneeAddress: '',
  consigneeTaxNumber: '',
  senderIataCode: '',
  consigneeIataCode: '',
  customsNumber: '',
  customsDuty: '',
  importVat: '',
  chargesVatCode: '',
  chargesVatCodeName: '',
  remarks: '',
  paymentTerms: '',
  issueNote: '',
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
  return { ...emptyFields, issueDate: toIsoDate(today), currency: 'HUF', items: [createItem()] };
}

/** Writes the input document: without empty fields, and with numbers in its own format. */
export function toDocument({ currency, items, customsDuty, importVat, ...texts }: InvoiceData): InvoiceDraft {
  return {
    template: formatTemplateId(templateId),
    currency,
    ...omitEmpty({
      ...texts,
      customsDuty: readTypedNumber(customsDuty),
      importVat: readTypedNumber(importVat),
    }),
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
  return { ...emptyFields, ...fields, items: items.map((item) => ({ ...emptyItem, ...item })) };
}
