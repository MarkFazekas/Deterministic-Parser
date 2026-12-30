import { OpenForm } from '@generator/form/testing';
import { beforeEach, describe, expect, it } from 'vitest';

import { LibristoPage } from './libristo-page';

const page = new OpenForm(LibristoPage);

beforeEach(() => page.open());

/** Chooses the kind of the document as a user would. */
async function chooseKind(kind: string): Promise<void> {
  const select = page.element.querySelector('select');
  if (select !== null) {
    select.value = kind;
    select.dispatchEvent(new Event('input', { bubbles: true }));
    select.dispatchEvent(new Event('change', { bubbles: true }));
  }
  await page.settle();
}

describe('totals', () => {
  it('have the shipping, the discount, the rounding and the total in both currencies', async () => {
    await page.type(page.field('Price', page.rows()[0]), '2375,5');
    await page.type(page.field('Price of the shipping'), '950');
    await page.type(page.field('Discount'), '63');
    await page.type(page.field('Currency of the VAT summary'), 'czk');
    await page.type(page.field('Exchange rate'), '0,07');

    const totals = page.element.querySelector('dl')?.textContent;
    for (const amount of ['950,00 Ft', '-63,00 Ft', '2,50 Ft', '3 265,00 Ft', '228,56 Kč']) {
      expect(totals).toContain(amount);
    }
    expect(page.element.textContent).not.toContain('Not final');
  });

  it.each(['Quantity', 'Price', 'Price of the shipping', 'Discount', 'Exchange rate'])(
    'are not final with a wrong %s',
    async (label) => {
      await page.type(page.field(label), 'x');

      expect(page.element.textContent).toContain('Not final');
    },
  );
});

it('hides in an order what only an invoice has', async () => {
  expect(page.element.textContent).toContain('Exchange rate');

  await chooseKind('order');

  expect(page.element.textContent).not.toContain('Exchange rate');
  expect(page.element.textContent).not.toContain('Invoice number');
  expect(page.element.querySelector('dl')?.textContent).not.toContain('VAT summary');
});

it('adds and removes items, with the focus on the next one', async () => {
  await page.click('Add item');
  expect(page.rows()).toHaveLength(2);
  expect(document.activeElement).toBe(page.field('Description', page.rows()[1]));

  await page.click('Remove item 1');
  expect(document.activeElement).toBe(page.field('Description', page.rows()[0]));
  await page.click('Remove item 1');
  expect(page.rows()).toHaveLength(0);
  expect(document.activeElement).toBe(page.button('Add item'));
});

it('names the empty important fields', async () => {
  const section = page.element.querySelector('gen-open-points');
  expect(section?.textContent).toContain('Items');

  await page.type(page.field('Invoice number'), '270063');
  await page.type(page.field('Order number'), '3140063');
  await page.type(page.field('Date of supply'), '2027-04-06');
  await page.type(page.field('Seller name'), 'Kettle & Fern');
  await page.type(page.field('Buyer name'), 'Northfield Test Museum');
  await page.type(page.field('Recipient name'), 'Casey Example');
  await page.type(page.field('Description', page.rows()[0]), 'Teapot');

  expect(section?.textContent.trim()).toBe('Every important field is filled in.');
});

it('leads the shell to the first error', async () => {
  await page.type(page.field('Price'), 'x');

  page.instance.focusFirstError();

  expect(document.activeElement).toBe(page.field('Price'));
  expect(page.instance.listErrors()).toStrictEqual([['items', 0, 'price']]);
});

it('fills in every field from a document', async () => {
  const saved = {
    template: 'invoice/libristo/0001',
    currency: 'EUR',
    settings: { kind: 'invoice' },
    invoiceNumber: '270063',
    orderNumber: '3140063',
    supplyDate: '2027-03-17',
    recipientName: 'Casey Example',
    shareTag: '#fern-friday',
    shipping: '0',
    vatCurrency: 'CZK',
    exchangeRate: '24.63',
    items: [{ description: 'Teapot', code: 'POT-0063-114', price: '9.35' }],
  };
  page.instance.loadDocument(saved);
  await page.settle();

  expect(page.instance.toDocument()).toStrictEqual(saved);
  expect(page.field('Date of issue').value).toBe('');
});
