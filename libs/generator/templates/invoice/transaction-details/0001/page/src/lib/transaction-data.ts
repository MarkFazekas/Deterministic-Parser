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
  type PageName,
  type PurchaseTotal,
  templateId,
  type TransactionDraft,
} from '@generator/invoice-transaction-details-0001-model';
import { formatTemplateId } from '@generator/shared';

/** The texts and dates that a document may leave out, all empty. */
const emptyTexts = {
  providerName: '',
  title: '',
  transactionDate: '',
  transactionTime: '',
  timeZone: '',
  transactionType: '',
  transactionId: '',
  transactionStatus: '',
  invoiceId: '',
  billingAgreementId: '',
  reason: '',
  note: '',
  billingAddress: '',
  addressStatus: '',
  trackingNote: '',
  paidFor: '',
  agreementNote: '',
  cardResponses: '',
  sellerName: '',
  sellerWebsite: '',
  sellerEmail: '',
  sellerPhone: '',
  receiverStatus: '',
  helpNote: '',
  memo: '',
};

/** The amounts that a document may leave out, all empty. */
const emptyAmounts = { amount: '', salesTax: '', shipping: '', handling: '', insurance: '', discount: '', fee: '' };

/** A step of the payment as typed. */
export interface ActivityData {
  readonly date: string;
  readonly type: string;
  readonly details: string;
  readonly grossAmount: string;
  readonly feeAmount: string;
}

/** A step that nobody has filled in yet, a new object for each row, because the form tells the rows apart by it. */
export function createActivity(): ActivityData {
  return { date: '', type: '', details: '', grossAmount: '', feeAmount: '' };
}

/** The fields of the form as typed; an empty field is an empty text. */
export type TransactionData = Readonly<typeof emptyTexts> &
  Readonly<typeof emptyAmounts> & {
    readonly currency: CurrencyCode;
    readonly items: readonly ItemData[];
    /** Every row is printed, so a new form has none. */
    readonly activities: readonly ActivityData[];
    readonly settings: {
      readonly pageName: PageName;
      readonly purchaseTotal: PurchaseTotal;
      readonly showZeroRows: boolean;
    };
  };

/** A new document, dated today. */
export function createTransaction(today: Date): TransactionData {
  return {
    ...emptyTexts,
    ...emptyAmounts,
    transactionDate: toIsoDate(today),
    currency: 'USD',
    items: [createItem(true)],
    activities: [],
    settings: defaultSettings,
  };
}

/** Writes the input document: without empty fields and unused items, and with numbers in its own format. */
export function toDocument({
  currency,
  settings,
  items,
  activities,
  amount,
  salesTax,
  shipping,
  handling,
  insurance,
  discount,
  fee,
  ...texts
}: TransactionData): TransactionDraft {
  return {
    template: formatTemplateId(templateId),
    currency,
    settings,
    ...omitEmpty({
      ...texts,
      amount: readTypedNumber(amount),
      salesTax: readTypedNumber(salesTax),
      shipping: readTypedNumber(shipping),
      handling: readTypedNumber(handling),
      insurance: readTypedNumber(insurance),
      discount: readTypedNumber(discount),
      fee: readTypedNumber(fee),
    }),
    items: toDocumentItems(items),
    ...(activities.length > 0 && {
      activities: activities.map((activity) =>
        omitEmpty({
          ...activity,
          grossAmount: readTypedNumber(activity.grossAmount),
          feeAmount: readTypedNumber(activity.feeAmount),
        }),
      ),
    }),
  };
}

/** A document that the input schema accepts, as a file holds it: a field is there or not, but never undefined. */
export type SavedTransaction = Pick<TransactionData, 'currency'> & {
  readonly template: string;
  readonly items?: readonly Partial<ItemData>[];
  readonly activities?: readonly Partial<ActivityData>[];
  readonly settings?: Partial<TransactionData['settings']>;
} & Partial<typeof emptyTexts & typeof emptyAmounts>;

/** Fills in the form from a saved document. What the document leaves out stays empty. */
export function fromDocument({
  template,
  currency,
  settings,
  items,
  activities = [],
  ...fields
}: SavedTransaction): TransactionData {
  return {
    ...emptyTexts,
    ...emptyAmounts,
    ...fields,
    currency,
    items: fromDocumentItems(items, true),
    activities: activities.map((activity) => ({ ...createActivity(), ...activity })),
    settings: { ...defaultSettings, ...settings },
  };
}
