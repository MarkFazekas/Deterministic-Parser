import { OpenForm } from '@generator/form/testing';
import { beforeEach, describe, expect, it } from 'vitest';

import { BillsoftPage } from './billsoft-page';

const page = new OpenForm(BillsoftPage);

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
    await page.type(page.field('Unit price', page.rows()[0]), '2375,5');
    await page.type(page.field('Quantity', page.rows()[0]), '4');
    await page.type(page.field('Discount', page.rows()[0]), '50');
    await page.type(page.field('VAT rate', page.rows()[0]), '20');

    const totals = page.element.querySelector('dl')?.textContent;
    expect(totals).toContain('4 751');
    expect(totals).toContain('VAT 20 %');
    expect(totals).toContain('5 701 Ft');
    expect(totals).toContain('Five thousand seven hundred one 00/100');
    expect(page.element.textContent).not.toContain('Not final');
  });

  it.each(['Quantity', 'Unit price', 'Discount', 'VAT rate'])('are not final with a wrong %s', async (label) => {
    await page.type(page.field(label), 'x');

    expect(page.element.textContent).toContain('Not final');
  });
});

it('asks for a paid proforma only in an invoice', async () => {
  await page.type(page.field('Paid proforma'), 'P-63');
  expect(page.instance.toDocument()).toMatchObject({ settings: { kind: 'invoice' }, proformaNumber: 'P-63' });

  await chooseKind('proforma');

  expect(page.element.textContent).not.toContain('Paid proforma');
  expect(page.instance.toDocument()).toMatchObject({ settings: { kind: 'proforma' } });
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

  await page.type(page.field('Document number'), 'TCW-63');
  await page.type(page.field('Due date'), '2027-04-06');
  await page.type(page.field('Seller name'), 'Tidewater Clock Workshop');
  await page.type(page.field('Customer name'), 'Casey Example');
  await page.type(page.field('Description', page.rows()[0]), 'Wall clock');

  expect(section?.textContent.trim()).toBe('Every important field is filled in.');
});

it('leads the shell to the first error', async () => {
  await page.type(page.field('Discount'), '101');

  page.instance.focusFirstError();

  expect(document.activeElement).toBe(page.field('Discount'));
  expect(page.instance.listErrors()).toStrictEqual([['items', 0, 'discountRate']]);
});

it('fills in every field from a document', async () => {
  const saved = {
    template: 'invoice/billsoft/0001',
    currency: 'EUR',
    settings: { kind: 'invoice' },
    documentNumber: 'TCW-63',
    proformaNumber: 'P-63',
    bankAccount: '0063 (Example Bank)',
    fulfilmentDate: '2027-03-17',
    complianceNote: 'Printed by a fictional program',
    items: [{ description: 'Dial', classification: '00.14', unitCost: '9.35', vatCode: 'NTR', vatCodeName: 'No tax' }],
  };
  page.instance.loadDocument(saved);
  await page.settle();

  expect(page.instance.toDocument()).toStrictEqual(saved);
  expect(page.field('Date of issue').value).toBe('');
});
