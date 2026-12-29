import { omitEmpty, readTypedNumber } from '@generator/form';

/** The fields that an item may leave out, all empty. */
const emptyItem = {
  description: '',
  note: '',
  quantity: '',
  unit: '',
  unitCost: '',
  vatRate: '',
  vatCode: '',
};

/** An item as typed. */
export type ItemData = Readonly<typeof emptyItem>;

/** The texts, dates and pictures that a document may leave out, all empty. */
export const emptyTexts = {
  logo: '',
  documentNumber: '',
  referenceNumber: '',
  sellerName: '',
  sellerAddress: '',
  sellerTaxNumber: '',
  sellerCompanyNumber: '',
  sellerEuVatNumber: '',
  bankAccount: '',
  iban: '',
  bankName: '',
  bankCode: '',
  customerName: '',
  customerAddress: '',
  customerTaxNumber: '',
  issueDate: '',
  fulfilmentDate: '',
  dueDate: '',
  paymentMethod: '',
  comment: '',
  legalNote: '',
  serviceNote: '',
  serviceLogo: '',
};

/** The texts, dates and pictures of a form as typed. */
export type InvoiceTexts = Readonly<typeof emptyTexts>;

/** A new item. Each is an object of its own, by which the form tells the rows apart. */
export function createItem(): ItemData {
  return { ...emptyItem };
}

/** Writes the texts and items of the input document: without empty fields, and with numbers in its own format. */
export function toDocumentParts({ items, ...texts }: InvoiceTexts & { readonly items: readonly ItemData[] }): Partial<
  typeof emptyTexts
> & {
  items: Partial<typeof emptyItem>[];
} {
  return {
    ...omitEmpty(texts),
    items: items.map(({ quantity, unitCost, vatRate, ...itemTexts }) =>
      omitEmpty({
        ...itemTexts,
        quantity: readSignedNumber(quantity),
        unitCost: readSignedNumber(unitCost),
        vatRate: readTypedNumber(vatRate),
      }),
    ),
  };
}

/** The shared reader knows no sign, and a comma may stand in a negative number too. */
function readSignedNumber(text: string): string {
  const number = text.trim();
  return number.startsWith('-') ? `-${readTypedNumber(number.slice(1))}` : readTypedNumber(number);
}

/** The items of a form from those of a saved document. What the document leaves out stays empty. */
export function fromDocumentItems(items: readonly Partial<ItemData>[] = []): ItemData[] {
  return items.map((item) => ({ ...emptyItem, ...item }));
}
