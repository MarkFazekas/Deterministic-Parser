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
  type InvoiceDraft,
  type Rounding,
  templateId,
} from '@generator/invoice-shift-network-0001-model';
import { formatTemplateId } from '@generator/shared';

/** The fields that a document may leave out, all empty. */
const emptyFields = {
  logo: '',
  sellerName: '',
  sellerAddress: '',
  clientName: '',
  clientAddress: '',
  invoiceNumber: '',
  issueDate: '',
  dueDate: '',
  accessUrl: '',
  offersUrl: '',
  supportEmail: '',
  supportPhone: '',
};

/** A payment as typed. */
export interface PaymentData {
  readonly date: string;
  readonly method: string;
  readonly amount: string;
}

/** A payment that nobody has filled in yet, a new object for each row, because the form tells the rows apart by it. */
export function createPayment(): PaymentData {
  return { date: '', method: '', amount: '' };
}

/** The fields of the form as typed; an empty field is an empty text. */
export type InvoiceData = Readonly<typeof emptyFields> & {
  readonly currency: CurrencyCode;
  readonly items: readonly ItemData[];
  /** Every row is printed, so a new form has none. */
  readonly payments: readonly PaymentData[];
  readonly settings: { readonly rounding: Rounding };
};

/** A new invoice, dated today. */
export function createInvoice(today: Date): InvoiceData {
  return {
    ...emptyFields,
    issueDate: toIsoDate(today),
    currency: 'USD',
    items: [createItem(true)],
    payments: [],
    settings: defaultSettings,
  };
}

/** Writes the input document: without empty fields and unused items, and with numbers in its own format. */
export function toDocument({ currency, settings, items, payments, ...texts }: InvoiceData): InvoiceDraft {
  return {
    template: formatTemplateId(templateId),
    currency,
    settings,
    ...omitEmpty(texts),
    items: toDocumentItems(items),
    ...(payments.length > 0 && {
      payments: payments.map((payment) => omitEmpty({ ...payment, amount: readTypedNumber(payment.amount) })),
    }),
  };
}

/** A document that the input schema accepts, as a file holds it: a field is there or not, but never undefined. */
export type SavedInvoice = Pick<InvoiceData, 'currency'> & {
  readonly template: string;
  readonly items?: readonly Partial<ItemData>[];
  readonly payments?: readonly Partial<PaymentData>[];
  readonly settings?: Partial<InvoiceData['settings']>;
} & Partial<typeof emptyFields>;

/** Fills in the form from a saved document. What the document leaves out stays empty. */
export function fromDocument({
  template,
  currency,
  settings,
  items,
  payments = [],
  ...fields
}: SavedInvoice): InvoiceData {
  return {
    ...emptyFields,
    ...fields,
    currency,
    items: fromDocumentItems(items, true),
    payments: payments.map((payment) => ({ ...createPayment(), ...payment })),
    settings: { ...defaultSettings, ...settings },
  };
}
