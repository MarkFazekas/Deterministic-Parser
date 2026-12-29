import { omitEmpty, readTypedNumber, toIsoDate } from '@generator/form';
import {
  type CurrencyCode,
  defaultSettings,
  type InvoiceDraft,
  type Settings,
  templateId,
} from '@generator/invoice-netfone-0001-model';
import { formatTemplateId } from '@generator/shared';

/** The fields that an item may leave out, all empty. */
const emptyItem = { description: '', vatRate: '', quantity: '', unit: '', duration: '', unitCost: '' };

/** The texts that a section may leave out, all empty. */
const emptySection = { contractNumber: '', contractName: '', phoneNumber: '', name: '' };

/** An item as typed. */
export type ItemData = Readonly<typeof emptyItem>;

/** A section as typed. */
export type SectionData = Readonly<typeof emptySection> & { readonly items: readonly ItemData[] };

/** The fields that a document may leave out, all empty. */
const emptyFields = {
  customerNumber: '',
  invoiceNumber: '',
  supplyDate: '',
  issueDate: '',
  dueDate: '',
  paymentMethod: '',
  barcode: '',
  logo: '',
  sellerName: '',
  sellerAddress: '',
  sellerBank: '',
  sellerAccount: '',
  sellerTaxNumber: '',
  sellerPhone: '',
  sellerEmail: '',
  sellerWebsite: '',
  customerName: '',
  customerAddress: '',
  customerTaxNumber: '',
  mailingAddress: '',
  notice: '',
  legalNotes: '',
};

/** The fields of the form as typed; an empty field is an empty text. */
export type InvoiceData = Readonly<typeof emptyFields> & {
  readonly currency: CurrencyCode;
  readonly settings: Readonly<Settings>;
  readonly sections: readonly SectionData[];
};

/** A new item. Each is an object of its own, by which the form tells the rows apart. */
export function createItem(): ItemData {
  return { ...emptyItem };
}

/** A new section with one item, also an object of its own. */
export function createSection(): SectionData {
  return { ...emptySection, items: [createItem()] };
}

/** A new invoice, dated today. */
export function createInvoice(today: Date): InvoiceData {
  return {
    ...emptyFields,
    issueDate: toIsoDate(today),
    currency: 'HUF',
    settings: defaultSettings,
    sections: [createSection()],
  };
}

/** Writes the input document: without empty fields, and with numbers in its own format. */
export function toDocument({ currency, settings, sections, ...texts }: InvoiceData): InvoiceDraft {
  return {
    template: formatTemplateId(templateId),
    currency,
    settings,
    ...omitEmpty(texts),
    sections: sections.map(({ items, ...sectionTexts }) => ({
      ...omitEmpty(sectionTexts),
      items: items.map(({ vatRate, quantity, unitCost, ...itemTexts }) =>
        omitEmpty({
          ...itemTexts,
          vatRate: readTypedNumber(vatRate),
          quantity: readSignedNumber(quantity),
          unitCost: readSignedNumber(unitCost),
        }),
      ),
    })),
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
  readonly sections?: readonly (Partial<typeof emptySection> & { readonly items?: readonly Partial<ItemData>[] })[];
} & Partial<typeof emptyFields>;

/** Fills in the form from a saved document. What the document leaves out stays empty. */
export function fromDocument({ template, settings, sections = [], ...fields }: SavedInvoice): InvoiceData {
  return {
    ...emptyFields,
    ...fields,
    settings: { ...defaultSettings, ...settings },
    sections: sections.map(({ items = [], ...texts }) => ({
      ...emptySection,
      ...texts,
      items: items.map((item) => ({ ...emptyItem, ...item })),
    })),
  };
}
