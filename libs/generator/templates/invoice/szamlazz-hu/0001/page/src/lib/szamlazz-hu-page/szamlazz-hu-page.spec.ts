import { OpenForm, pixel } from '@generator/form/testing';
import { beforeEach, describe, expect, it } from 'vitest';

import { SzamlazzHuPage } from './szamlazz-hu-page';

const page = new OpenForm(SzamlazzHuPage);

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
  it('have the net price, the VAT by rate and the total', async () => {
    await page.type(page.field('Unit price', page.rows()[0]), '735,5');
    await page.type(page.field('Quantity', page.rows()[0]), '4');
    await page.type(page.field('VAT rate', page.rows()[0]), '20');

    expect(totals()).toContain('2 942');
    expect(totals()).toContain('VAT 20 %');
    expect(totals()).toContain('3 530 Ft');
    expect(page.element.textContent).not.toContain('Not final');
  });

  it.each(['Quantity', 'Unit price', 'VAT rate', 'VAT value'])('are not final with a wrong %s', async (label) => {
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

it('names the empty important fields, and the earlier document only for a credit note', async () => {
  const section = page.element.querySelector('gen-open-points');
  expect(section?.textContent).toContain('Items');

  await page.type(page.field('Document number'), 'BW-2027-417');
  await page.type(page.field('Payment due'), '2027-03-30');
  await page.type(page.field('Seller name'), 'Brightwater Garden Goods');
  await page.type(page.field('Buyer name'), 'Casey Example');
  await page.type(page.field('Description', page.rows()[0]), 'Garden bench');
  expect(section?.textContent.trim()).toBe('Every important field is filled in.');

  await chooseKind('credit-note');
  expect(section?.textContent).toContain('Number of the earlier document');
});

it('says why a proforma cannot be electronic', async () => {
  page.element.querySelector<HTMLInputElement>('input[type="checkbox"]')?.click();
  await page.settle();
  expect(page.instance.listErrors()).toStrictEqual([]);

  await chooseKind('proforma');

  expect(page.instance.listErrors()).toStrictEqual([['settings', 'electronic']]);
  expect(page.element.textContent).toContain('only an invoice or a credit note is electronic');
});

it('leads the shell to the first error', async () => {
  await page.type(page.field('Service name'), 'EXAMPLE BILL');

  page.instance.focusFirstError();

  expect(document.activeElement).toBe(page.field('Service name'));
  expect(page.instance.listErrors()).toStrictEqual([['serviceName']]);
});

it('fills in every field from a document', async () => {
  const saved = {
    template: 'invoice/szamlazz-hu/0001',
    currency: 'EUR',
    settings: {
      kind: 'credit-note',
      electronic: true,
      currencySign: 'code',
      commentWidth: 'half',
      design: 'earlier',
    },
    accentColor: '#0b7a75',
    logo: `data:image/png;base64,${pixel}`,
    referenceNumber: 'BW-2027-398',
    fulfilmentDate: '2027-03-09',
    items: [{ description: 'Garden bench', quantity: '-2', unitCost: '735.5', vatCode: 'ABR' }],
    comment: 'The gate squeaks.',
    serviceLogo: `data:image/png;base64,${pixel}`,
    serviceName: 'EXAMPLE BILL',
  };
  page.instance.loadDocument(saved);
  await page.settle();

  expect(page.instance.toDocument()).toStrictEqual(saved);
  expect(page.field('Date of issue').value).toBe('');
});
