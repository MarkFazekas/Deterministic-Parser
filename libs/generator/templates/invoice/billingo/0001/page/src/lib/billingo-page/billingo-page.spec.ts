import { OpenForm, pixel } from '@generator/form/testing';
import { beforeEach, describe, expect, it } from 'vitest';

import { BillingoPage } from './billingo-page';

const page = new OpenForm(BillingoPage);

beforeEach(() => page.open());

async function chooseKind(kind: string): Promise<void> {
  const field = page.field('Kind of document');
  field.value = kind;
  field.dispatchEvent(new Event('change'));
  field.dispatchEvent(new Event('input'));
  await page.settle();
}

function totals(): string {
  return page.element.querySelector('dl')?.textContent ?? '';
}

describe('totals', () => {
  it('have the net total, the VAT by rate and the total due', async () => {
    await page.type(page.field('Net unit price', page.rows()[0]), '428,5');
    await page.type(page.field('Quantity', page.rows()[0]), '6');
    await page.type(page.field('VAT rate', page.rows()[0]), '20');

    expect(totals()).toContain('2 571 Ft');
    expect(totals()).toContain('20% VAT');
    expect(totals()).toContain('3 085 Ft');
    expect(page.element.textContent).not.toContain('Not final');
  });

  it.each(['Quantity', 'Net unit price', 'VAT rate'])('are not final with a wrong %s', async (label) => {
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

it('names the empty important fields, and the earlier document only for a correction', async () => {
  const section = page.element.querySelector('gen-open-points');
  expect(section?.textContent).toContain('Items');

  await page.type(page.field('Document number'), 'RP-2028-316');
  await page.type(page.field('Due date'), '2028-02-26');
  await page.type(page.field('Seller name'), 'Riverside Paddles');
  await page.type(page.field('Buyer name'), 'Casey Example');
  await page.type(page.field('Description', page.rows()[0]), 'Kayak paddle');
  expect(section?.textContent.trim()).toBe('Every important field is filled in.');

  await chooseKind('corrective-invoice');
  expect(section?.textContent).toContain('Number of the earlier document');
});

it('says why a proforma cannot be electronic', async () => {
  page.element.querySelector<HTMLInputElement>('input[type="checkbox"]')?.click();
  await page.settle();
  expect(page.instance.listErrors()).toStrictEqual([]);

  await chooseKind('proforma');
  expect(page.instance.listErrors()).toStrictEqual([['settings', 'electronic']]);
  expect(page.element.textContent).toContain('a proforma cannot be electronic');

  page.instance.focusFirstError();
  expect(document.activeElement).toBe(page.element.querySelector('input[type="checkbox"]'));
});

it('leads the shell to the first error', async () => {
  await page.type(page.field('Quantity'), 'x');

  page.instance.focusFirstError();

  expect(document.activeElement).toBe(page.field('Quantity'));
  expect(page.instance.listErrors()).toStrictEqual([['items', 0, 'quantity']]);
});

it('fills in every field from a document', async () => {
  const saved = {
    template: 'invoice/billingo/0001',
    currency: 'EUR',
    settings: { kind: 'corrective-invoice', electronic: true, paid: true, design: 'earlier' },
    logo: `data:image/png;base64,${pixel}`,
    referenceNumber: 'RP-2028-316',
    iban: 'EX00000000000014',
    fulfilmentDate: '2028-02-09',
    items: [{ description: 'Kayak paddle', quantity: '-2', unitCost: '428.5', vatCode: 'NTX' }],
    comment: 'Paddles float.',
    legalNote: 'Printed with care.',
    serviceLogo: `data:image/png;base64,${pixel}`,
  };
  page.instance.loadDocument(saved);
  await page.settle();

  expect(page.instance.toDocument()).toStrictEqual(saved);
  expect(page.field('Issue date').value).toBe('');
});
