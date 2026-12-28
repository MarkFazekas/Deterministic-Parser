import { omitEmpty, readTypedNumber, toIsoDate } from '@generator/form';
import { type CurrencyCode, type ReceiptDraft, templateId } from '@generator/invoice-purchase-confirmed-0001-model';
import { formatTemplateId } from '@generator/shared';

/** The fields that a document may leave out, all empty. */
const emptyFields = {
  sellerName: '',
  sellerEmail: '',
  logo: '',
  sellerAddress: '',
  sellerTaxNumber: '',
  customerName: '',
  customerEmail: '',
  customerAddress: '',
  purchaseDate: '',
  invoiceNumber: '',
  transactionNumber: '',
  paymentMethod: '',
  productName: '',
  productImage: '',
  price: '',
  couponCode: '',
  couponDuration: '',
  discount: '',
  discountRate: '',
  taxRate: '',
};

/** The fields of the form as typed; an empty field is an empty text. */
export type ReceiptData = Readonly<typeof emptyFields> & { readonly currency: CurrencyCode };

/** A new receipt, dated today. */
export function createReceipt(today: Date): ReceiptData {
  return { ...emptyFields, purchaseDate: toIsoDate(today), currency: 'USD' };
}

/** Writes the input document: without empty fields, and with numbers in its own format. */
export function toDocument({ currency, price, discount, discountRate, taxRate, ...texts }: ReceiptData): ReceiptDraft {
  return {
    template: formatTemplateId(templateId),
    currency,
    ...omitEmpty({
      ...texts,
      price: readTypedNumber(price),
      discount: readTypedNumber(discount),
      discountRate: readTypedNumber(discountRate),
      taxRate: readTypedNumber(taxRate),
    }),
  };
}

/** A document that the input schema accepts, as a file holds it: a field is there or not, but never undefined. */
export type SavedReceipt = Pick<ReceiptData, 'currency'> & { readonly template: string } & Partial<typeof emptyFields>;

/** Fills in the form from a saved document. What the document leaves out stays empty. */
export function fromDocument({ template, ...fields }: SavedReceipt): ReceiptData {
  return { ...emptyFields, ...fields };
}
