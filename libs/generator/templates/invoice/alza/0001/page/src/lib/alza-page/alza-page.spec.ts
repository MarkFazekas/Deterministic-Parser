import { OpenForm, pixel } from '@generator/form/testing';
import { beforeEach, describe, expect, it } from 'vitest';

import { AlzaPage } from './alza-page';

const page = new OpenForm(AlzaPage);

beforeEach(() => page.open());

async function chooseCredit(): Promise<void> {
  const field = page.field('Kind of document');
  field.value = 'credit-note';
  field.dispatchEvent(new Event('change'));
  field.dispatchEvent(new Event('input'));
  await page.settle();
}

function totals(): string {
  return page.element.querySelector('dl')?.textContent ?? '';
}

describe('totals', () => {
  it('have the VAT by rate, the rounding and the amount to pay', async () => {
    await page.type(page.field('Price of one unit with VAT'), '1241');
    await page.type(page.field('Quantity'), '3');
    await page.type(page.field('VAT rate'), '20');

    expect(totals()).toContain('VAT 20 %620,50');
    expect(totals()).toContain('Total with VAT3 723,00');
    expect(totals()).toContain('Rounding-3,00');
    expect(totals()).toContain('To pay3 720,00 HUF');
    expect(page.element.textContent).not.toContain('Not final');
  });

  it.each(['Quantity', 'Price of one unit with VAT', 'VAT rate'])('are not final with a wrong %s', async (label) => {
    await page.type(page.field(label), 'x');

    expect(page.element.textContent).toContain('Not final');
  });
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

it('adds offers and erasure codes', async () => {
  await page.click('Add offer');
  expect(document.activeElement).toBe(page.field('Service'));
  await page.type(page.field('Service'), 'yearly cleaning');
  await page.click('Add erasure code');
  await page.type(page.field('Code for erasing'), 'SAMPLE-014');

  expect(page.instance.toDocument()).toMatchObject({
    offers: [{ service: 'yearly cleaning' }],
    erasureCodes: [{ code: 'SAMPLE-014' }],
  });
});

it('names the empty important fields, and the original invoice only for a credit note', async () => {
  const section = page.element.querySelector('gen-open-points');
  expect(section?.textContent).toContain('Items');

  await page.type(page.field('Document number'), 'BIRD-27-0417');
  await page.type(page.field('Payment due'), '2027-03-24');
  await page.type(page.field('Seller name'), 'Brightwater Birdhouses');
  await page.type(page.field('Customer name'), 'Casey Example');
  await page.type(page.field('Description'), 'Birdhouse');
  expect(section?.textContent.trim()).toBe('Every important field is filled in.');

  await chooseCredit();
  expect(section?.textContent).toContain('Original invoice');
});

it('shows the bank account for an invoice and the original invoice for a credit note', async () => {
  expect(page.field('IBAN')).toBeDefined();
  expect(() => page.field('Original invoice')).toThrow('Nothing is called');

  await chooseCredit();

  expect(page.field('Original invoice')).toBeDefined();
  expect(() => page.field('IBAN')).toThrow('Nothing is called');
});

it('leads the shell to the first error', async () => {
  await page.type(page.field('Document number'), 'bird 14');

  page.instance.focusFirstError();

  expect(document.activeElement).toBe(page.field('Document number'));
  expect(page.instance.listErrors()).toStrictEqual([['documentNumber']]);
});

it('fills in every field from a document', async () => {
  const saved = {
    template: 'invoice/alza/0001',
    currency: 'EUR',
    settings: { kind: 'credit-note' },
    logo: `data:image/png;base64,${pixel}`,
    originalInvoiceNumber: 'BIRD-27-0398',
    originalInvoiceDate: '2027-02-19',
    items: [{ code: 'BT204', quantity: '2', unitPrice: '-735.5' }],
    erasureCodes: [{ product: 'BT204' }],
    offers: [{ service: 'yearly cleaning', price: '940' }],
    stamp: `data:image/png;base64,${pixel}`,
  };
  page.instance.loadDocument(saved);
  await page.settle();

  expect(page.instance.toDocument()).toStrictEqual(saved);
  expect(page.field('Date of issue').value).toBe('');
});
