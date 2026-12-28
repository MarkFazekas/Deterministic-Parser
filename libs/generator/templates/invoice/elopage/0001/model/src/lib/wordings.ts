/* cspell:disable -- half of the file is German */
import type { Language } from './settings';

/** The number of a month in an ISO date. */
export type MonthNumber = '01' | '02' | '03' | '04' | '05' | '06' | '07' | '08' | '09' | '10' | '11' | '12';

/** Everything that the template prints by itself in one language. */
interface Wording {
  readonly months: Readonly<Record<MonthNumber, string>>;
  /** By the days since Sunday; empty where the original prints none. */
  readonly weekdays: Readonly<Partial<Record<string, string>>>;
  /** How the time of the last change of the payment follows its day. */
  readonly moment: { readonly join: string; readonly oClock: string };
  readonly resellerOf: string;
  readonly vatId: string;
  readonly taxNumber: string;
  readonly invoice: string;
  readonly cancellation: string;
  readonly cancellationOf: string;
  readonly cancellationFrom: string;
  readonly invoiceNumber: string;
  readonly customerId: string;
  readonly customerEmail: string;
  readonly invoiceDate: string;
  readonly position: string;
  readonly description: string;
  readonly quantity: string;
  readonly netUnitPrice: string;
  readonly taxRate: string;
  readonly grossUnitPrice: string;
  readonly totalGross: string;
  readonly performancePeriod: string;
  readonly discount: string;
  readonly total: string;
  readonly subtotalNet: string;
  readonly tax: string;
  readonly taxTotal: string;
  readonly reverseChargeNote: string;
  /** Around the country, the rate and the amount of the tax that was not charged. */
  readonly waivedTax: { readonly start: string; readonly amount: string; readonly end: string };
  readonly payment: {
    readonly heading: string;
    readonly updated: string;
    readonly received: string;
    readonly transactionId: string;
    readonly method: string;
    readonly bankDetails: string;
    readonly recipient: string;
    readonly customerId: string;
    readonly customerEmail: string;
    readonly invoiceNumber: string;
    readonly invoiceDate: string;
    readonly total: string;
    readonly status: string;
    readonly paid: string;
  };
  readonly footer: {
    readonly request: string;
    readonly options: string;
    readonly link: string;
    readonly end: string;
  };
}

/**
 * The wordings of the newest original in each language, with their mistakes. No original has the English words of a
 * cancellation, the tax number of the seller or the German words of a bank transfer; those are translations.
 */
export const wordings: Readonly<Record<Language, Wording>> = {
  en: {
    months: {
      '01': 'January',
      '02': 'February',
      '03': 'March',
      '04': 'April',
      '05': 'May',
      '06': 'June',
      '07': 'July',
      '08': 'August',
      '09': 'September',
      '10': 'October',
      '11': 'November',
      '12': 'December',
    },
    weekdays: {},
    moment: { join: ' ', oClock: '' },
    resellerOf: 'Payment provider and licensed reseller of',
    vatId: 'VAT ID',
    taxNumber: 'Tax number',
    invoice: 'Invoice',
    cancellation: 'Cancellation invoice',
    cancellationOf: 'Cancellation invoice for invoice no.',
    cancellationFrom: 'dated',
    invoiceNumber: 'Invoice No:',
    customerId: 'Customer ID:',
    customerEmail: 'Customer email:',
    invoiceDate: 'Invoice Date:',
    position: 'Pos',
    description: 'Description',
    quantity: 'Qty',
    netUnitPrice: 'Net unit price',
    taxRate: 'Vat %',
    grossUnitPrice: 'Gross unit price',
    totalGross: 'Total gross',
    performancePeriod: 'performance period:',
    discount: 'Discount',
    total: 'Total',
    subtotalNet: 'Subtotal Net',
    tax: 'VAT',
    taxTotal: 'Vat total',
    reverseChargeNote: 'Recipient of the service is liable for VAT according to reverse charge mechanism.',
    waivedTax: {
      start:
        'Recipient of the service is liable for VAT according to reverse charge mechanism. Valid VAT ID was applied, ' +
        'due to reverse charge mechanism the VAT was set to 0,00, and the VAT amount of',
      amount: 'of',
      end: 'has been deducted.',
    },
    payment: {
      heading: 'Payment details',
      updated: 'time updated',
      received: 'Received payment:',
      transactionId: 'Transaction ID:',
      method: 'Payment method:',
      bankDetails: 'Bank Details:',
      recipient: 'Recipient:',
      customerId: 'Customer id:',
      customerEmail: 'Customer email:',
      invoiceNumber: 'Invoice NO:',
      invoiceDate: 'Invoice Date:',
      total: 'Total:',
      status: 'Payment status:',
      paid: 'Paid',
    },
    footer: {
      request: 'We ask you to pay this invoice at the latest by the date of payment deadline above.',
      options: 'You have several options to pay.',
      link: 'Click here to pay',
      end: 'or click the link in the email to get redirected to the payment page.',
    },
  },
  de: {
    months: {
      '01': 'Januar',
      '02': 'Februar',
      '03': 'März',
      '04': 'April',
      '05': 'Mai',
      '06': 'Juni',
      '07': 'Juli',
      '08': 'August',
      '09': 'September',
      '10': 'Oktober',
      '11': 'November',
      '12': 'Dezember',
    },
    weekdays: {
      '0': 'Sonntag',
      '1': 'Montag',
      '2': 'Dienstag',
      '3': 'Mittwoch',
      '4': 'Donnerstag',
      '5': 'Freitag',
      '6': 'Samstag',
    },
    moment: { join: ', ', oClock: ' Uhr' },
    resellerOf: 'Zahlungsanbieter und lizenzierter Händler von',
    vatId: 'Umsatzsteuer-IdNr.',
    taxNumber: 'Steuernummer',
    invoice: 'Rechnung',
    cancellation: 'Stornorechnung',
    cancellationOf: 'Stornorechnung für Rechnung Nr.',
    cancellationFrom: 'vom',
    invoiceNumber: 'Rechnungsnr.:',
    customerId: 'Kunden-ID:',
    customerEmail: 'Kunden-E-Mail:',
    invoiceDate: 'Rechnungsdatum:',
    position: 'Pos',
    description: 'Bezeichnung',
    quantity: 'Anz.',
    netUnitPrice: 'Stückpreis Netto',
    taxRate: 'USt. %',
    grossUnitPrice: 'Stückpreis Brutto',
    totalGross: 'Bruttopreis',
    performancePeriod: 'Leistungszeitraum:',
    discount: 'Rabatt',
    total: 'Gesamt',
    subtotalNet: 'Nettosumme',
    tax: 'USt.',
    taxTotal: 'USt. Gesamt',
    reverseChargeNote: 'Steuerschuldnerschaft des Leistungsempfängers (Reverse charge)',
    waivedTax: {
      start:
        'Steuerschuldnerschaft des Leistungsempfängers (Reverse-Charge-Verfahren). Aufgrund gültiger USt.-ID wurde ' +
        'gemäß Reverse-Charge-Verfahren die USt. auf 0,00 gesetzt und der USt.-Betrag von',
      amount: 'in Höhe von',
      end: 'nicht in Rechnung gestellt.',
    },
    payment: {
      heading: 'Details der Zahlung',
      updated: 'Zuletzt geändert',
      received: 'Zahlungseingang:',
      transactionId: 'Transaktions-ID:',
      method: 'Zahlungsart',
      bankDetails: 'Bankverbindung:',
      recipient: 'Empfänger:',
      customerId: 'Kunden-ID:',
      customerEmail: 'Kunden E-Mail:',
      invoiceNumber: 'Rechnungsnummer:',
      invoiceDate: 'Rechnungsdatum:',
      total: 'Total:',
      status: 'Zahlungsstatus:',
      paid: 'Bezahlt',
    },
    footer: {
      request: 'Wir bitten diese Rechnung spätestens bis zum oben angegebenem Zahlungsziel zu bezahlen.',
      options: 'Verschiedene Zahlungsarten stehen zur Verfügung. Zum Bezahlen',
      link: 'hier klicken',
      end: 'oder den Link in der E-Mail-Benachrichtigung zu dieser Rechnung aufrufen, um zum Zahlungsformular zu gelangen.',
    },
  },
};
