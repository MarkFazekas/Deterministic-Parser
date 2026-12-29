import { createItem, fromDocumentItems, type ItemData, omitEmpty, toDocumentItems, toIsoDate } from '@generator/form';
import {
  type AddressHeading,
  defaultSettings,
  templateId,
  type TransactionDraft,
} from '@generator/invoice-transaction-details-0003-model';
import type { CurrencyCode } from '@generator/invoice-transaction-details-model';
import { emptyPaymentAmounts, emptyPaymentTexts, readAmounts } from '@generator/invoice-transaction-details-page';
import { formatTemplateId } from '@generator/shared';

const { billingAddress, sellerPhone, ...sharedTexts } = emptyPaymentTexts;

/** The texts, dates and amounts that a document may leave out, all empty. */
const emptyFields = {
  ...sharedTexts,
  shippingAddress: '',
  discountName: '',
  paidTo: '',
  helpLink: '',
  memo: '',
  ...emptyPaymentAmounts,
};

/** The fields of the form as typed; an empty field is an empty text. */
export type TransactionData = Readonly<typeof emptyFields> & {
  readonly currency: CurrencyCode;
  readonly items: readonly ItemData[];
  readonly settings: { readonly addressHeading: AddressHeading };
};

/** A new document, dated today. */
export function createTransaction(today: Date): TransactionData {
  return {
    ...emptyFields,
    transactionDate: toIsoDate(today),
    currency: 'USD',
    items: [createItem(true)],
    settings: defaultSettings,
  };
}

/** Writes the input document: without empty fields and unused items, and with numbers in its own format. */
export function toDocument({ currency, settings, items, ...fields }: TransactionData): TransactionDraft {
  return {
    template: formatTemplateId(templateId),
    currency,
    settings,
    ...omitEmpty({ ...fields, ...readAmounts(fields) }),
    items: toDocumentItems(items),
  };
}

/** A document that the input schema accepts, as a file holds it: a field is there or not, but never undefined. */
export type SavedTransaction = Pick<TransactionData, 'currency'> & {
  readonly template: string;
  readonly items?: readonly Partial<ItemData>[];
  readonly settings?: Partial<TransactionData['settings']>;
} & Partial<typeof emptyFields>;

/** Fills in the form from a saved document. What the document leaves out stays empty. */
export function fromDocument({ template, currency, settings, items, ...fields }: SavedTransaction): TransactionData {
  return {
    ...emptyFields,
    ...fields,
    currency,
    items: fromDocumentItems(items, true),
    settings: { ...defaultSettings, ...settings },
  };
}
