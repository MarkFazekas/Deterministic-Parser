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
  defaultSettings,
  type ReceiptDraft,
  templateId,
} from '@generator/invoice-terms-and-notes-0001-model';
import { formatTemplateId } from '@generator/shared';

/** The fields that a document may leave out, all empty. */
const emptyFields = {
  logo: '',
  sellerName: '',
  sellerPhone: '',
  sellerAddress: '',
  sellerWebsite: '',
  customerName: '',
  customerPhone: '',
  customerEmail: '',
  customerAddress: '',
  receiptNumber: '',
  paidDate: '',
  discount: '',
  terms: '',
};

/** The fields of the form as typed; an empty field is an empty text. */
export type ReceiptData = Readonly<typeof emptyFields> & {
  readonly currency: CurrencyCode;
  readonly items: readonly ItemData[];
  readonly settings: { readonly showTotal: boolean };
};

/** A new receipt, dated today. */
export function createReceipt(today: Date): ReceiptData {
  return {
    ...emptyFields,
    paidDate: toIsoDate(today),
    currency: 'USD',
    items: [createItem()],
    settings: defaultSettings,
  };
}

/** Writes the input document: without empty fields and unused items, and with numbers in its own format. */
export function toDocument({ currency, settings, items, discount, ...texts }: ReceiptData): ReceiptDraft {
  return {
    template: formatTemplateId(templateId),
    currency,
    settings,
    ...omitEmpty(texts),
    items: toDocumentItems(items),
    ...omitEmpty({ discount: readTypedNumber(discount) }),
  };
}

/** A document that the input schema accepts, as a file holds it: a field is there or not, but never undefined. */
export type SavedReceipt = Pick<ReceiptData, 'currency'> & {
  readonly template: string;
  readonly items?: readonly Partial<ItemData>[];
  readonly settings?: Partial<ReceiptData['settings']>;
} & Partial<typeof emptyFields>;

/** Fills in the form from a saved document. What the document leaves out stays empty. */
export function fromDocument({ template, currency, settings, items, ...fields }: SavedReceipt): ReceiptData {
  return {
    ...emptyFields,
    ...fields,
    currency,
    items: fromDocumentItems(items),
    settings: { ...defaultSettings, ...settings },
  };
}
