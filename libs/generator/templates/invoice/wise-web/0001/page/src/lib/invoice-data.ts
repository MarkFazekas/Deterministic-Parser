import {
  type CurrencyCode,
  type DateFormat,
  defaultSettings,
  type InvoiceDraft,
  type Rounding,
  templateId,
} from '@generator/invoice-wise-web-0001-model';
import { formatTemplateId } from '@generator/shared';

import { readTypedNumber } from './typed-number';

/** An item as typed. */
export interface ItemData {
  readonly description: string;
  readonly unitCost: string;
  readonly quantity: string;
}

/** The fields of the form as typed; an empty field is an empty text. */
export interface InvoiceData {
  readonly logo: string;
  readonly invoiceNumber: string;
  readonly purchaseOrder: string;
  readonly issueDate: string;
  readonly dueDate: string;
  readonly currency: CurrencyCode;
  readonly companyDetails: string;
  readonly billTo: string;
  readonly items: readonly ItemData[];
  readonly discount: string;
  readonly taxRate: string;
  readonly shipping: string;
  readonly terms: string;
  readonly bankDetails: string;
  readonly settings: { readonly rounding: Rounding; readonly dateFormat: DateFormat };
}

const paymentDays = 15;

/** The fields that a document may leave out, all empty. */
const emptyFields = {
  logo: '',
  invoiceNumber: '',
  purchaseOrder: '',
  issueDate: '',
  dueDate: '',
  companyDetails: '',
  billTo: '',
  discount: '',
  taxRate: '',
  shipping: '',
  terms: '',
  bankDetails: '',
};

/** An item row that nobody has filled in yet. */
export function createItem(): ItemData {
  return { description: '', unitCost: '', quantity: '1' };
}

/** Tells whether an item row has been filled in; an unused one is not part of the invoice. */
export function isItemUsed({ description, unitCost, quantity }: ItemData): boolean {
  const unused = createItem();
  return description.trim() !== '' || unitCost.trim() !== '' || !['', unused.quantity].includes(quantity.trim());
}

/** A new invoice, dated today and due 15 days later. */
export function createInvoice(today: Date): InvoiceData {
  const dueDay = new Date(today.getFullYear(), today.getMonth(), today.getDate() + paymentDays);
  return {
    ...emptyFields,
    issueDate: toIsoDate(today),
    dueDate: toIsoDate(dueDay),
    currency: 'USD',
    items: [createItem()],
    settings: defaultSettings,
  };
}

/** Writes the input document: without empty fields and unused items, and with numbers in its own format. */
export function toDocument({ currency, settings, items, ...fields }: InvoiceData): InvoiceDraft {
  const { discount, taxRate, shipping, ...texts } = fields;
  return {
    template: formatTemplateId(templateId),
    currency,
    settings,
    ...omitEmpty(texts),
    items: items.filter((item) => isItemUsed(item)).map((item) => omitEmpty(readNumbers(item))),
    ...omitEmpty({
      discount: readTypedNumber(discount),
      taxRate: readTypedNumber(taxRate),
      shipping: readTypedNumber(shipping),
    }),
  };
}

/** A document that the input schema accepts, as a file holds it: a field is there or not, but never undefined. */
export type SavedInvoice = Pick<InvoiceData, 'currency'> & {
  readonly template: string;
  readonly items?: readonly Partial<ItemData>[];
  readonly settings?: Partial<InvoiceData['settings']>;
} & Partial<typeof emptyFields>;

/** Fills in the form from a saved document. What the document leaves out stays empty. */
export function fromDocument({ template, currency, settings, items = [], ...fields }: SavedInvoice): InvoiceData {
  return {
    ...emptyFields,
    ...fields,
    currency,
    items: items.length > 0 ? items.map((item) => fromDocumentItem(item)) : [createItem()],
    settings: { ...defaultSettings, ...settings },
  };
}

/** An item that would look like an unused row is printed all the same, so it gets the price that it stands for. */
function fromDocumentItem({ description = '', unitCost = '', quantity = '' }: Partial<ItemData>): ItemData {
  const item = { description, unitCost, quantity };
  return isItemUsed(item) ? item : { ...item, unitCost: '0' };
}

function readNumbers({ description, unitCost, quantity }: ItemData): ItemData {
  return { description, unitCost: readTypedNumber(unitCost), quantity: readTypedNumber(quantity) };
}

function omitEmpty<Fields extends object>(fields: Fields): Partial<Fields> {
  return Object.fromEntries(Object.entries(fields).filter(([, value]) => value !== '')) as Partial<Fields>;
}

/** The day of the local time zone, unlike `toISOString`. */
function toIsoDate(day: Date): string {
  const [year, month, date] = [day.getFullYear(), day.getMonth() + 1, day.getDate()].map(String);
  return [year?.padStart(4, '0'), month?.padStart(2, '0'), date?.padStart(2, '0')].join('-');
}
