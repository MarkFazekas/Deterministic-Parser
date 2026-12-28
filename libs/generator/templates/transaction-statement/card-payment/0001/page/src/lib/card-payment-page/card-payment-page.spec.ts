import { OpenForm, pixel } from '@generator/form/testing';
import { beforeEach, describe, expect, it } from 'vitest';

import { CardPaymentPage } from './card-payment-page';

const page = new OpenForm(CardPaymentPage);

beforeEach(() => page.open());

function openPoints(): string | null | undefined {
  return page.element.querySelector('gen-open-points')?.textContent;
}

/** The titles and details of all contacts. */
function contacts(): string[] {
  const fields = page.element.querySelectorAll<HTMLInputElement>(':scope li [aria-label^="Contact"] input');
  return [...fields].map(({ value }) => value);
}

it('asks for the required fields until they are filled in', async () => {
  expect(openPoints()).toContain('there is no PDF without them');
  expect(page.instance.listErrors()).toStrictEqual([['bankName'], ['amount']]);

  await page.type(page.field('Bank name'), 'Example Bank');
  await page.type(page.field('Amount'), '1234,5');
  expect(openPoints()).not.toContain('there is no PDF without them');
  expect(page.element.textContent).toContain('Prints as 1,234.50 USD');
  expect(page.instance.listErrors()).toStrictEqual([]);
});

it('names the important fields, of which one is enough to know the account', async () => {
  await page.type(page.field('Bank name'), 'Example Bank');
  await page.type(page.field('Amount'), '5');
  await page.type(page.field('Account holder'), 'Alex Sample');
  await page.type(page.field('Merchant'), 'Example Books');
  await page.type(page.field('IBAN'), '');
  expect(openPoints()).toContain('IBAN or account number');
  expect(page.element.textContent).toContain('Empty. You can continue');

  await page.type(page.field('Account number'), '00000012345678');
  expect(openPoints()?.trim()).toBe('Every important field is filled in.');
  expect(page.element.textContent).not.toContain('Empty. You can continue');
});

it('warns about a payment after the statement date, but not while one of the dates is missing', async () => {
  await page.type(page.field('Statement date'), '2026-12-05');
  await page.type(page.field('Value date'), '2026-12-06');
  expect(page.element.textContent).toContain('After the statement date');

  await page.type(page.field('Value date'), '2026-12-05');
  expect(page.element.textContent).not.toContain('After the statement date');

  await page.type(page.field('Statement date'), '');
  expect(page.element.textContent).not.toContain('After the statement date');
  expect(page.instance.listErrors()).toContainEqual(['generatedDate']);
});

describe('contacts', () => {
  it('are added at the end, and leave the focus near when removed', async () => {
    await page.click('Add contact');
    expect(document.activeElement).toBe(page.field('Title'));
    await page.type(page.field('Title'), 'Customer service');
    await page.click('Add contact');
    expect(contacts()).toStrictEqual(['Customer service', '', '', '']);

    await page.click('Remove contact 2');
    expect(document.activeElement).toBe(page.field('Title'));
    expect(contacts()).toStrictEqual(['Customer service', '']);

    await page.click('Remove contact 1');
    expect(document.activeElement).toBe(page.button('Add contact'));
  });

  it('get their problems in their own row', async () => {
    await page.click('Add contact');
    await page.click('Add contact');
    const [, second] = page.element.querySelectorAll<HTMLElement>('[role="group"][aria-label^="Contact "]');
    await page.type(page.field('Detail', second), String.fromCodePoint(1));

    expect(page.instance.listErrors()).toContainEqual(['contacts', 1, 'detail']);
  });
});

describe('for the shell', () => {
  it('leads to the first field that needs correction', () => {
    page.instance.focusFirstError();

    expect(document.activeElement).toBe(page.field('Bank name'));
  });

  it('fills in every field from a document, and writes the same document', async () => {
    const saved = {
      template: 'transaction-statement/card-payment/0001',
      currency: 'EUR',
      bankName: 'Example Bank',
      generatedDate: '2026-12-27',
      valueDate: '2026-12-05',
      amount: '19.99',
      logo: `data:image/png;base64,${pixel}`,
      cardNumber: '400000******0002',
      qrImage: `data:image/png;base64,${pixel}`,
      contacts: [{ title: 'Customer service' }],
    };
    page.instance.loadDocument(saved);
    await page.settle();

    expect(page.instance.toDocument()).toStrictEqual(saved);
    expect(page.field('Currency').value).toBe('EUR - Euro');
    expect([...page.element.querySelectorAll('img')].map(({ alt }) => alt)).toStrictEqual([
      'Chosen logo',
      'Chosen QR image',
    ]);
  });
});
