import { OpenForm } from '@generator/form/testing';
import { beforeEach, describe, expect, it } from 'vitest';

import { TensoftPage } from './tensoft-page';

const page = new OpenForm(TensoftPage);

beforeEach(() => page.open());

describe('totals', () => {
  it('have the net amount, the VAT by rate and the amount payable', async () => {
    await page.type(page.field('Unit price', page.rows()[0]), '2375,5');
    await page.type(page.field('Quantity', page.rows()[0]), '4');
    await page.type(page.field('VAT rate', page.rows()[0]), '20');

    const totals = page.element.querySelector('dl')?.textContent;
    expect(totals).toContain('9,502.00');
    expect(totals).toContain('VAT 20%');
    expect(totals).toContain('11,402.40 Ft');
    expect(page.element.textContent).not.toContain('Not final');
  });

  it.each(['Quantity', 'Unit price', 'VAT rate'])('are not final with a wrong %s', async (label) => {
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

it('names the empty important fields', async () => {
  const section = page.element.querySelector('gen-open-points');
  expect(section?.textContent).toContain('Items');

  await page.type(page.field('Invoice number'), '63/2027');
  await page.type(page.field('Due date'), '2027-04-06');
  await page.type(page.field('Seller name'), 'Cedar Quay Boatyard');
  await page.type(page.field('Customer name'), 'Casey Example');
  await page.type(page.field('Description', page.rows()[0]), 'Oar');

  expect(section?.textContent.trim()).toBe('Every important field is filled in.');
});

it('leads the shell to the first error', async () => {
  await page.type(page.field('Unit price'), 'x');

  page.instance.focusFirstError();

  expect(document.activeElement).toBe(page.field('Unit price'));
  expect(page.instance.listErrors()).toStrictEqual([['items', 0, 'unitCost']]);
});

it('fills in every field from a document', async () => {
  const saved = {
    template: 'invoice/tensoft/0001',
    currency: 'EUR',
    documentNumber: '63/2027',
    iban: 'XX00-0063',
    customerNumber: '630',
    accountingDate: '2027-03-17',
    note: 'Bring a trailer',
    items: [{ description: 'Oar', identifier: 'OAR-014', unitCost: '9.35', vatRate: '5' }],
  };
  page.instance.loadDocument(saved);
  await page.settle();

  expect(page.instance.toDocument()).toStrictEqual(saved);
  expect(page.field('Date of issue').value).toBe('');
});
