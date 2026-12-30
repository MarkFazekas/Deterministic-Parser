import { readFileSync } from 'node:fs';

import { expect, test } from '@playwright/test';

import { readPdf } from './read-pdf.ts';
import { findSamples } from './samples.ts';

/** Fields that are not printed as they are written. */
const otherFields = new Set([
  'template',
  'currency',
  'settings',
  'logo',
  'accentColor',
  'issueDate',
  'orderDate',
  'purchaseDate',
  'dueDate',
  'effectiveDate',
  'paidDate',
  'date',
  'serviceDate',
  'unitCost',
  'price',
  'laterPrice',
  'quantity',
  'discount',
  'discountRate',
  'taxRate',
  'tax',
  'shipping',
  'installmentFee',
  'productImage',
  'bankName', // only without a logo
  'qrImage',
  'generatedDate',
  'valueDate',
  'amount',
  'kind',
  'resellerLogo',
  'cancelledInvoiceDate',
  'performanceDate',
  'reverseChargeRate',
  'reverseChargeAmount',
  'paymentDate',
  'paymentUpdatedDate',
  'transactionDate',
  'transactionTime',
  'grossAmount',
  'reducedGrossAmount',
  'feeAmount',
  'salesTax',
  'handling',
  'insurance',
  'fee',
  'serviceLogo',
  'fulfilmentDate',
  'accountingDate',
  'periodStart',
  'periodEnd',
  'vatRate',
  'vat',
  'receivedDate',
  'originalInvoiceDate',
  'unitPrice',
  'pricePer',
  'availableUntil',
  'advertLogo',
  'stamp',
  'supplyDate',
  'barcode',
  'qrCode',
  'certificateLogo',
  'previousInvoiceDate',
  'previousBalance',
  'customsDuty',
  'importVat',
  'vatCurrency',
  'exchangeRate',
]);

/** Collects the texts of an input document. */
function findTexts(value: unknown): string[] {
  return typeof value === 'string'
    ? [value]
    : Object.entries(value as object)
        .filter(([key]) => !otherFields.has(key))
        .flatMap(([, entry]) => findTexts(entry));
}

for (const { name, input, pdf } of findSamples()) {
  test(`${name} prints its texts completely`, async () => {
    const lines = findTexts(JSON.parse(readFileSync(input, 'utf8'))).flatMap((text) =>
      // Square brackets mark a link of a legal text and are not printed.
      text.replaceAll(/[^\S\n]|[[\]]/g, '').split('\n'),
    );

    const pages = await readPdf(pdf);
    // A long word is broken into lines without a hyphen.
    const printed = pages
      .flatMap((page) => page.lines)
      .join('')
      .replaceAll(/\s/g, '');

    expect(lines.filter((line) => !printed.includes(line))).toEqual([]);
  });
}
