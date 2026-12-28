import { omitEmpty, readTypedNumber, toIsoDate } from '@generator/form';
import { formatTemplateId } from '@generator/shared';
import {
  type CurrencyCode,
  type StatementDraft,
  templateId,
} from '@generator/transaction-statement-card-payment-0001-model';

/** A way to reach the bank, as typed. */
export interface ContactData {
  readonly title: string;
  readonly detail: string;
}

/** The fields that a document may leave out, all empty. */
const optionalFields = {
  logo: '',
  accountHolder: '',
  address: '',
  county: '',
  iban: '',
  bic: '',
  accountNumber: '',
  merchant: '',
  paidTo: '',
  cardNumber: '',
  authorizationCode: '',
  qrImage: '',
  legalText: '',
  copyrightHolder: '',
};

/** The fields that every document has. */
interface RequiredFields {
  readonly currency: CurrencyCode;
  readonly bankName: string;
  readonly generatedDate: string;
  readonly valueDate: string;
  readonly amount: string;
}

/** The fields of the form as typed; an empty field is an empty text. */
export type StatementData = RequiredFields &
  Readonly<typeof optionalFields> & { readonly contacts: readonly ContactData[] };

/** A new statement of a payment made today. */
export function createStatement(today: Date): StatementData {
  const day = toIsoDate(today);
  return {
    ...optionalFields,
    currency: 'USD',
    bankName: '',
    generatedDate: day,
    valueDate: day,
    amount: '',
    contacts: [],
  };
}

/** Writes the input document: without empty optional fields, and with numbers in its own format. */
export function toDocument({
  currency,
  bankName,
  generatedDate,
  valueDate,
  amount,
  iban,
  cardNumber,
  contacts,
  ...texts
}: StatementData): StatementDraft {
  return {
    template: formatTemplateId(templateId) as StatementDraft['template'],
    currency,
    bankName,
    generatedDate,
    valueDate,
    amount: readTypedNumber(amount),
    ...omitEmpty({ ...texts, iban: readTypedIban(iban), cardNumber: readTypedCardNumber(cardNumber) }),
    ...(contacts.length > 0 && {
      contacts: contacts.map(({ title, detail }) => ({ title, ...omitEmpty({ detail }) })),
    }),
  };
}

/** A document that the input schema accepts, as a file holds it: a field is there or not, but never undefined. */
export type SavedStatement = RequiredFields &
  Partial<typeof optionalFields> & {
    readonly template: string;
    readonly contacts?: readonly (Pick<ContactData, 'title'> & Partial<ContactData>)[];
  };

/** Fills in the form from a saved document. What the document leaves out stays empty. */
export function fromDocument({ template, contacts = [], ...fields }: SavedStatement): StatementData {
  return { ...optionalFields, ...fields, contacts: contacts.map((contact) => ({ detail: '', ...contact })) };
}

/** People write an IBAN in groups of four, and in small letters too. */
function readTypedIban(text: string): string {
  return text.replaceAll(/\s/g, '').toUpperCase();
}

/** Accepts spaces, and any usual sign for the hidden digits. A full number stays as it is, to be reported. */
function readTypedCardNumber(text: string): string {
  return text.replaceAll(/\s/g, '').replace(/^(\d{6})[*•xX.…]+(\d{4})$/, '$1******$2');
}
