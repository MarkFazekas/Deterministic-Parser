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
    logo: '',
    invoiceNumber: '',
    purchaseOrder: '',
    issueDate: toIsoDate(today),
    dueDate: toIsoDate(dueDay),
    currency: 'USD',
    companyDetails: '',
    billTo: '',
    items: [createItem()],
    discount: '',
    taxRate: '',
    shipping: '',
    terms: '',
    bankDetails: '',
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
