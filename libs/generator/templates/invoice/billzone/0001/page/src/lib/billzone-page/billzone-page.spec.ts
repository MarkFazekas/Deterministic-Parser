import { OpenForm, pixel } from '@generator/form/testing';
import { beforeEach, describe, expect, it } from 'vitest';

import { BillzonePage } from './billzone-page';

const page = new OpenForm(BillzonePage);

beforeEach(() => page.open());

describe('totals', () => {
  it('have the net value, the VAT by rate and the total, without decimals for forints', async () => {
    await page.type(page.field('Unit price', page.rows()[0]), '2375,5');
    await page.type(page.field('Quantity', page.rows()[0]), '4');
    await page.type(page.field('VAT rate', page.rows()[0]), '20');
    await page.type(page.field('VAT code', page.rows()[0]), 'K1');

    const totals = page.element.querySelector('dl')?.textContent;
    expect(totals).toContain('9,502');
    expect(totals).toContain('VAT 20% (K1)');
    expect(totals).toContain('1,900');
    expect(totals).toContain('11,402 HUF');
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

  await page.type(page.field('Invoice number'), 'SP-2027-063');
  await page.type(page.field('Payment due'), '2027-04-06');
  await page.type(page.field('Seller name'), 'Saddle & Spoke Ltd.');
  await page.type(page.field('Customer name'), 'Casey Example');
  await page.type(page.field('Description', page.rows()[0]), 'Puncture repair');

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
    template: 'invoice/billzone/0001',
    currency: 'EUR',
    logo: `data:image/png;base64,${pixel}`,
    sellerEuVatNumber: 'EX00000063',
    bankName: 'Example Bank',
    partnerCode: 'P-0417',
    fulfilmentDate: '2027-03-17',
    comment: 'Please ring twice.',
    serviceVersion: '7.0.3',
    items: [{ description: 'Horn', quantity: '2', unitCost: '9.35', vatRate: '20', vatCode: 'K1' }],
  };
  page.instance.loadDocument(saved);
  await page.settle();

  expect(page.instance.toDocument()).toStrictEqual(saved);
  expect(page.field('Invoice date').value).toBe('');
});
