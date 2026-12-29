import { OpenForm, pixel } from '@generator/form/testing';
import { beforeEach, describe, expect, it } from 'vitest';

import { InnvoicePage } from './innvoice-page';

const page = new OpenForm(InnvoicePage);

beforeEach(() => page.open());

async function chooseKind(kind: string): Promise<void> {
  const field = page.field('Kind of document');
  field.value = kind;
  field.dispatchEvent(new Event('change', { bubbles: true }));
  field.dispatchEvent(new Event('input', { bubbles: true }));
  await page.settle();
}

describe('totals', () => {
  it('have the net amount, the VAT by rate and the total, also in words', async () => {
    await page.type(page.field('Unit price', page.rows()[0]), '1187,75');
    await page.type(page.field('Quantity', page.rows()[0]), '4');
    await page.type(page.field('VAT rate', page.rows()[0]), '20');

    const totals = page.element.querySelector('dl')?.textContent;
    expect(totals).toContain('4 751 Ft');
    expect(totals).toContain('VAT 20 %');
    expect(totals).toContain('5 701 Ft');
    expect(totals).toContain('five thousand seven hundred one');
    expect(page.element.textContent).not.toContain('Not final');
  });

  it.each(['Quantity', 'Unit price', 'VAT rate'])('are not final with a wrong %s', async (label) => {
    await page.type(page.field(label), 'x');

    expect(page.element.textContent).toContain('Not final');
  });
});

it('hides in a proforma what only an invoice has', async () => {
  await page.type(page.field('Earlier proforma'), '630014');
  await page.type(page.field('Date of supply'), '2027-02-16');
  expect(page.instance.toDocument()).toMatchObject({ proformaNumber: '630014', fulfilmentDate: '2027-02-16' });

  await chooseKind('proforma');

  expect(page.element.textContent).not.toMatch(/Earlier proforma|Date of supply|PAID!/);
  expect(page.instance.toDocument()).toMatchObject({ settings: { kind: 'proforma', paid: false } });
  expect(page.instance.toDocument()).not.toHaveProperty('proformaNumber');
  expect(page.instance.listErrors()).toStrictEqual([]);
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

  await page.type(page.field('Document number'), '2027/000063');
  await page.type(page.field('Due date'), '2027-04-06');
  await page.type(page.field('Seller name'), 'High Wind Kite Loft');
  await page.type(page.field('Customer name'), 'Casey Example');
  await page.type(page.field('Description', page.rows()[0]), 'Box kite');

  expect(section?.textContent.trim()).toBe('Every important field is filled in.');
});

it('leads the shell to the first error', async () => {
  await page.type(page.field('VAT rate'), 'x');

  page.instance.focusFirstError();

  expect(document.activeElement).toBe(page.field('VAT rate'));
  expect(page.instance.listErrors()).toStrictEqual([['items', 0, 'vatRate']]);
});

it('fills in every field from a document', async () => {
  const saved = {
    template: 'invoice/innvoice/0001',
    currency: 'EUR',
    settings: { kind: 'invoice', paid: true },
    logo: `data:image/png;base64,${pixel}`,
    documentNumber: '2027/000063',
    proformaNumber: '630014',
    sellerEuVatNumber: 'XX00000063',
    fulfilmentDate: '2027-03-17',
    note: 'Dry the kite.',
    softwareNote: 'A fictional service prepared this',
    items: [{ description: 'Reel', note: 'Oak', unitCost: '9.35', vatCode: 'KTX', vatCodeName: 'No tax' }],
  };
  page.instance.loadDocument(saved);
  await page.settle();

  expect(page.instance.toDocument()).toStrictEqual(saved);
  expect(page.field('Date of issue').value).toBe('');
});
