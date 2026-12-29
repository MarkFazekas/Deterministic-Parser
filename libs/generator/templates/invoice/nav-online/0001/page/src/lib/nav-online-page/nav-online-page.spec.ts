import { OpenForm, pixel } from '@generator/form/testing';
import { beforeEach, describe, expect, it } from 'vitest';

import { NavOnlinePage } from './nav-online-page';

const noBreakSpace = '\u{A0}';
const page = new OpenForm(NavOnlinePage);

beforeEach(() => page.open());

async function chooseCreditNote(): Promise<void> {
  const field = page.field('Kind of document');
  field.value = 'credit-note';
  field.dispatchEvent(new Event('change'));
  field.dispatchEvent(new Event('input'));
  await page.settle();
}

function totals(): string {
  return (page.element.querySelector('dl')?.textContent ?? '').replaceAll(noBreakSpace, ' ');
}

describe('totals', () => {
  it('have the net value, the VAT by rate and the amount to pay', async () => {
    await page.type(page.field('Unit price', page.rows()[0]), '2375,5');
    await page.type(page.field('Quantity', page.rows()[0]), '4');
    await page.type(page.field('VAT rate', page.rows()[0]), '20');

    expect(totals()).toContain('9 502,00 HUF');
    expect(totals()).toContain('VAT 20%');
    expect(totals()).toContain('1 900,40 HUF');
    expect(totals()).toContain('11 402,40 HUF');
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

it('names the empty important fields, and the cancelled invoice only for a credit note', async () => {
  const section = page.element.querySelector('gen-open-points');
  expect(section?.textContent).toContain('Items');

  await page.type(page.field('Document number'), 'TK-2027-58');
  await page.type(page.field('Payment due'), '2027-04-02');
  await page.type(page.field('Seller name'), 'Tandem Kite Works');
  await page.type(page.field('Buyer name'), 'Casey Example');
  await page.type(page.field('Description', page.rows()[0]), 'Kite repair');
  expect(section?.textContent.trim()).toBe('Every important field is filled in.');

  await chooseCreditNote();
  expect(section?.textContent).toContain('Cancelled invoice');
});

it('says why a credit note cannot be electronic', async () => {
  page.element.querySelector<HTMLInputElement>('input[type="checkbox"]')?.click();
  await page.settle();
  expect(page.instance.listErrors()).toStrictEqual([]);

  await chooseCreditNote();

  expect(page.instance.listErrors()).toStrictEqual([['settings', 'electronic']]);
  expect(page.element.textContent).toContain('a credit note is not electronic');
});

it('shows how the period prints once both of its days are there', async () => {
  await page.type(page.field('First day of the period'), '2027-02-08');
  expect(page.element.textContent).not.toContain('Prints as 2027.02.08.-');

  await page.type(page.field('Last day of the period'), '2027-02-21');

  expect(page.element.textContent).toContain('Prints as 2027.02.08.-2027.02.21.');
});

it('leads the shell to the first error', async () => {
  await page.type(page.field('First day of the period'), '2027-02-08');

  page.instance.focusFirstError();

  expect(document.activeElement).toBe(page.field('Last day of the period'));
  expect(page.instance.listErrors()).toStrictEqual([['periodEnd']]);
});

it('fills in every field from a document', async () => {
  const saved = {
    template: 'invoice/nav-online/0001',
    currency: 'EUR',
    settings: { kind: 'credit-note', electronic: false, design: 'earlier' },
    serviceLogo: `data:image/png;base64,${pixel}`,
    serviceNote: 'Example Billing',
    referenceNumber: 'TK-2027-51',
    sellerRegistrationNumber: '00002742',
    fulfilmentDate: '2027-03-17',
    periodStart: '2027-02-08',
    periodEnd: '2027-02-21',
    items: [
      { description: 'Box kite', classification: 'List K: 12-1', quantity: '-2', unitCost: '735.5', vatCode: 'MGN' },
    ],
  };
  page.instance.loadDocument(saved);
  await page.settle();

  expect(page.instance.toDocument()).toStrictEqual(saved);
  expect(page.field('Date of issue').value).toBe('');
});
