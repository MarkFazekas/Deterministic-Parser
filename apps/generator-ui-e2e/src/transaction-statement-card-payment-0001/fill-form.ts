import type { Page } from '@playwright/test';

import { chooseCurrency, chooseLogo } from '../form-parts';

/** The part of an input document that the tests type into the form. */
export interface SampleStatement extends Readonly<Partial<Record<keyof typeof labels, string>>> {
  readonly currency: string;
  readonly logo?: string;
  readonly qrImage?: string;
  readonly contacts?: readonly { readonly title: string; readonly detail?: string }[];
}

/** Every text, number and date outside the contacts, with its label in the form. */
const labels = {
  bankName: 'Bank name',
  generatedDate: 'Statement date',
  accountHolder: 'Account holder',
  address: 'Address',
  county: 'County, state or region',
  iban: 'IBAN',
  bic: 'BIC',
  accountNumber: 'Account number',
  valueDate: 'Value date',
  amount: 'Amount',
  merchant: 'Merchant',
  paidTo: 'Paid to',
  cardNumber: 'Card number',
  authorizationCode: 'Authorization code',
  legalText: 'Legal text',
  copyrightHolder: 'Copyright holder',
} as const;

/** Fills in a new form as a user would, with everything that an input document has. */
export async function fillForm(page: Page, statement: SampleStatement): Promise<void> {
  for (const field of Object.keys(labels) as (keyof typeof labels)[]) {
    await page.getByLabel(labels[field], { exact: true }).fill(statement[field] ?? '');
  }
  await chooseCurrency(page, statement.currency);
  const { contacts = [] } = statement;
  for (const [index, { title, detail = '' }] of contacts.entries()) {
    await page.getByRole('button', { name: 'Add contact' }).click();
    const contact = page.getByRole('group', { name: `Contact ${String(index + 1)}`, exact: true });
    await contact.getByLabel('Title').fill(title);
    await contact.getByLabel('Detail').fill(detail);
  }
  if (statement.logo !== undefined) {
    await chooseLogo(page, statement.logo);
  }
  if (statement.qrImage !== undefined) {
    await chooseLogo(page, statement.qrImage, 'QR image');
  }
}
