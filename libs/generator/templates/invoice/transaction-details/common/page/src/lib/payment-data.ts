import { readTypedNumber } from '@generator/form';

/** The texts and dates that every version has and a document may leave out, all empty. */
export const emptyPaymentTexts = {
  providerName: '',
  title: '',
  transactionDate: '',
  transactionTime: '',
  timeZone: '',
  transactionType: '',
  transactionId: '',
  transactionStatus: '',
  invoiceId: '',
  billingAddress: '',
  addressStatus: '',
  trackingNote: '',
  sellerName: '',
  sellerWebsite: '',
  sellerEmail: '',
  sellerPhone: '',
  receiverStatus: '',
  helpNote: '',
};

/** The amounts that every version has and a document may leave out, all empty. */
export const emptyPaymentAmounts = { salesTax: '', shipping: '', handling: '', insurance: '', discount: '', fee: '' };

/** Writes typed amounts in the format of the input document. */
export function readAmounts(amounts: Readonly<typeof emptyPaymentAmounts>): typeof emptyPaymentAmounts {
  return {
    salesTax: readTypedNumber(amounts.salesTax),
    shipping: readTypedNumber(amounts.shipping),
    handling: readTypedNumber(amounts.handling),
    insurance: readTypedNumber(amounts.insurance),
    discount: readTypedNumber(amounts.discount),
    fee: readTypedNumber(amounts.fee),
  };
}
