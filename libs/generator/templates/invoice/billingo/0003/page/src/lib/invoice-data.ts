import { toIsoDate } from '@generator/form';
import { defaultSettings, type InvoiceDraft, type Settings, templateId } from '@generator/invoice-billingo-0003-model';
import type { CurrencyCode } from '@generator/invoice-billingo-model';
import {
  createItem,
  emptyTexts,
  fromDocumentItems,
  type InvoiceTexts,
  type ItemData,
  toDocumentParts,
} from '@generator/invoice-billingo-page';
import { formatTemplateId } from '@generator/shared';

/**
 * The fields of the form as typed; an empty field is an empty text. `referenceNumber` belongs to the shared fields only:
 * this version does not print it, so it has no field and stays empty.
 */
export type InvoiceData = InvoiceTexts & {
  readonly currency: CurrencyCode;
  readonly items: readonly ItemData[];
  readonly settings: Readonly<Settings>;
};

/** A new invoice, dated today. */
export function createInvoice(today: Date): InvoiceData {
  return {
    ...emptyTexts,
    issueDate: toIsoDate(today),
    currency: 'HUF',
    items: [createItem()],
    settings: defaultSettings,
  };
}

/** Writes the input document. */
export function toDocument({ currency, settings, ...parts }: InvoiceData): InvoiceDraft {
  return { template: formatTemplateId(templateId), currency, settings, ...toDocumentParts(parts) };
}

/** A document that the input schema accepts, as a file holds it: a field is there or not, but never undefined. */
export type SavedInvoice = Pick<InvoiceData, 'currency'> & {
  readonly template: string;
  readonly items?: readonly Partial<ItemData>[];
  readonly settings?: Partial<InvoiceData['settings']>;
} & Partial<Omit<InvoiceTexts, 'referenceNumber'>>;

/** Fills in the form from a saved document. What the document leaves out stays empty. */
export function fromDocument({ template, items, settings, ...fields }: SavedInvoice): InvoiceData {
  return {
    ...emptyTexts,
    ...fields,
    items: fromDocumentItems(items),
    settings: { ...defaultSettings, ...settings },
  };
}
