import { omitEmpty, readTypedNumber, toIsoDate } from '@generator/form';
import {
  type CurrencyCode,
  defaultSettings,
  type NumberLabel,
  type ReceiptDraft,
  templateId,
} from '@generator/invoice-teachable-0001-model';
import { formatTemplateId } from '@generator/shared';

/** The texts that a document may leave out, all empty. */
const emptyFields = {
  schoolName: '',
  ownerName: '',
  logo: '',
  supplierAddress: '',
  supplierTaxId: '',
  customerName: '',
  customerEmail: '',
  billingAddress: '',
  customerTaxId: '',
  deliveryAddress: '',
  orderNumber: '',
  purchaseDate: '',
  issueDate: '',
  paymentMethod: '',
  cardholder: '',
  productName: '',
  productId: '',
  price: '',
  discountCode: '',
  discount: '',
  taxRate: '',
};

/** The fields of the form as typed; an empty field is an empty text. */
export type ReceiptData = Readonly<typeof emptyFields> & {
  readonly currency: CurrencyCode;
  readonly reverseCharge: boolean;
  readonly settings: { readonly numberLabel: NumberLabel; readonly schoolNameOnTop: boolean };
};

/** A new receipt, bought and issued today. */
export function createReceipt(today: Date): ReceiptData {
  const date = toIsoDate(today);
  return {
    ...emptyFields,
    purchaseDate: date,
    issueDate: date,
    currency: 'USD',
    reverseCharge: false,
    settings: defaultSettings,
  };
}

/** Writes the input document: without empty fields, and with numbers in its own format. */
export function toDocument({
  currency,
  settings,
  reverseCharge,
  price,
  discount,
  taxRate,
  ...texts
}: ReceiptData): ReceiptDraft {
  return {
    template: formatTemplateId(templateId),
    currency,
    settings,
    ...omitEmpty({
      ...texts,
      price: readTypedNumber(price),
      discount: readTypedNumber(discount),
      taxRate: readTypedNumber(taxRate),
    }),
    ...(reverseCharge && { reverseCharge }),
  };
}

/** A document that the input schema accepts, as a file holds it: a field is there or not, but never undefined. */
export type SavedReceipt = Pick<ReceiptData, 'currency'> & {
  readonly template: string;
  readonly reverseCharge?: boolean;
  readonly settings?: Partial<ReceiptData['settings']>;
} & Partial<typeof emptyFields>;

/** Fills in the form from a saved document. What the document leaves out stays empty. */
export function fromDocument({ template, settings, ...fields }: SavedReceipt): ReceiptData {
  return { ...emptyFields, reverseCharge: false, ...fields, settings: { ...defaultSettings, ...settings } };
}
