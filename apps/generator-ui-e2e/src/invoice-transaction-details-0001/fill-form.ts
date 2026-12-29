import type { Page } from '@playwright/test';

import { chooseCurrency, fillItems, item, type SampleItem } from '../form-parts';

/** The part of an input document that the tests type into the form. */
export interface SampleTransaction extends Readonly<Partial<Record<keyof typeof labels, string>>> {
  readonly currency: string;
  readonly settings?: {
    readonly design?: string;
    readonly pageName?: string;
    readonly purchaseTotal?: string;
    readonly showZeroRows?: boolean;
  };
  readonly items?: readonly (SampleItem & { readonly productNumber?: string })[];
  readonly activities?: readonly SampleActivity[];
}

interface SampleActivity {
  readonly date?: string;
  readonly type?: string;
  readonly details?: string;
  readonly grossAmount?: string;
  readonly feeAmount?: string;
}

/** Every text, date and amount outside the lists, with its label in the form. */
const labels = {
  providerName: 'Provider name',
  title: 'Title',
  transactionDate: 'Date of payment',
  transactionTime: 'Time of payment',
  timeZone: 'Time zone',
  transactionType: 'Transaction type',
  transactionId: 'Transaction ID',
  transactionStatus: 'Transaction status',
  invoiceId: 'Invoice ID',
  billingAgreementId: 'Billing agreement ID',
  reason: 'Reason',
  note: 'Note to the seller',
  billingAddress: 'Billing address',
  addressStatus: 'Address status',
  trackingNote: 'Text about tracking',
  amount: 'Amount without items',
  paidFor: 'Paid for',
  salesTax: 'Sales tax',
  shipping: 'Shipping',
  handling: 'Handling',
  insurance: 'Insurance',
  discount: 'Discount',
  fee: 'Transaction fee',
  agreementNote: 'Link to the agreement',
  cardResponses: 'Answers of the card',
  sellerName: 'Seller name',
  sellerWebsite: 'Seller website',
  sellerEmail: 'Seller email',
  sellerPhone: 'Seller phone',
  receiverStatus: 'Seller status',
  helpNote: 'Text about help',
  memo: 'Memo',
} as const;

/** Fills in a new form as a user would, with everything that an input document has. */
export async function fillForm(page: Page, transaction: SampleTransaction): Promise<void> {
  for (const field of Object.keys(labels) as (keyof typeof labels)[]) {
    await page.getByLabel(labels[field], { exact: true }).fill(transaction[field] ?? '');
  }
  await chooseCurrency(page, transaction.currency);
  const {
    pageName = 'Transaction details',
    design = 'newest',
    purchaseTotal = 'negative',
    showZeroRows = true,
  } = transaction.settings ?? {};
  await page.getByLabel('Design').selectOption(design);
  await page.getByLabel('Text above the title').selectOption(pageName);
  await page.getByLabel('Second purchase total').selectOption(purchaseTotal);
  await page.getByLabel('Print tax, shipping, handling and insurance of 0').setChecked(showZeroRows);
  await fillItemsWithNumbers(page, transaction.items);
  await fillActivities(page, transaction.activities);
}

async function fillItemsWithNumbers(page: Page, items: SampleTransaction['items'] = []): Promise<void> {
  await fillItems(page, items);
  for (const [index, { productNumber = '' }] of items.entries()) {
    await item(page, index + 1)
      .getByLabel('Item ID')
      .fill(productNumber);
  }
}

async function fillActivities(page: Page, activities: readonly SampleActivity[] = []): Promise<void> {
  for (const [index, activity] of activities.entries()) {
    const { date = '', type = '', details = '', grossAmount = '', feeAmount = '' } = activity;
    await page.getByRole('button', { name: 'Add step' }).click();
    const row = page.getByRole('group', { name: `Step ${String(index + 1)}`, exact: true });
    await row.getByLabel('Date of the step').fill(date);
    await row.getByLabel('Type of the step').fill(type);
    await row.getByLabel('Details of the step').fill(details);
    await row.getByLabel('Amount of the step').fill(grossAmount);
    await row.getByLabel('Fee of the step').fill(feeAmount);
  }
}
