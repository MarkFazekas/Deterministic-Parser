import { omitEmpty, readTypedNumber, toIsoDate } from '@generator/form';
import {
  type CurrencyCode,
  defaultSettings,
  type InvoiceDraft,
  type Settings,
  templateId,
} from '@generator/invoice-billsoft-0001-model';
import { formatTemplateId } from '@generator/shared';

/** The fields that an item may leave out, all empty. */
const emptyItem = {
  description: '',
  classification: '',
  note: '',
  quantity: '',
  unit: '',
  unitCost: '',
  discountRate: '',
  vatRate: '',
  vatCode: '',
  vatCodeName: '',
};

/** An item as typed. */
export type ItemData = Readonly<typeof emptyItem>;

/** The fields that a document may leave out, all empty. */
const emptyFields = {
  documentNumber: '',
  proformaNumber: '',
  sellerName: '',
  sellerAddress: '',
  sellerTaxNumber: '',
  bankAccount: '',
  sellerEmail: '',
  customerName: '',
  customerAddress: '',
  customerTaxNumber: '',
  paymentMethod: '',
  issueDate: '',
  fulfilmentDate: '',
  dueDate: '',
  softwareNote: '',
  complianceNote: '',
};

/** The fields of the form as typed; an empty field is an empty text. */
export type InvoiceData = Readonly<typeof emptyFields> & {
  readonly currency: CurrencyCode;
  readonly settings: Readonly<Settings>;
  readonly items: readonly ItemData[];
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
    settings: defaultSettings,
    items: [createItem()],
  };
}

/**
 * Writes the input document: without empty fields, with numbers in its own format, and without the paid proforma, which
 * the form hides, in a proforma.
 */
export function toDocument({ currency, settings, items, proformaNumber, ...texts }: InvoiceData): InvoiceDraft {
  return {
    template: formatTemplateId(templateId),
    currency,
    settings,
    ...omitEmpty({ ...texts, proformaNumber: settings.kind === 'invoice' ? proformaNumber : '' }),
    items: items.map(({ quantity, unitCost, discountRate, vatRate, ...itemTexts }) =>
      omitEmpty({
        ...itemTexts,
        quantity: readTypedNumber(quantity),
        unitCost: readTypedNumber(unitCost),
        discountRate: readTypedNumber(discountRate),
        vatRate: readTypedNumber(vatRate),
      }),
    ),
  };
}

/** A document that the input schema accepts, as a file holds it: a field is there or not, but never undefined. */
export type SavedInvoice = Pick<InvoiceData, 'currency'> & {
  readonly template: string;
  readonly settings?: Partial<InvoiceData['settings']>;
  readonly items?: readonly Partial<ItemData>[];
} & Partial<typeof emptyFields>;

/** Fills in the form from a saved document. What the document leaves out stays empty. */
export function fromDocument({ template, settings, items = [], ...fields }: SavedInvoice): InvoiceData {
  return {
    ...emptyFields,
    ...fields,
    settings: { ...defaultSettings, ...settings },
    items: items.map((item) => ({ ...emptyItem, ...item })),
  };
}
