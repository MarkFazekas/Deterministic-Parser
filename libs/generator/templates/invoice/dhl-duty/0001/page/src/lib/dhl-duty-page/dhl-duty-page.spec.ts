import { OpenForm, pixel } from '@generator/form/testing';
import { beforeEach, describe, expect, it } from 'vitest';

import { DhlDutyPage } from './dhl-duty-page';

const page = new OpenForm(DhlDutyPage);

beforeEach(() => page.open());

describe('totals', () => {
  it('show the total of the invoice apart from the public charges', async () => {
    await page.type(page.field('Unit price', page.rows()[0]), '1187,75');
    await page.type(page.field('Quantity', page.rows()[0]), '4');
    await page.type(page.field('VAT rate', page.rows()[0]), '20');
    await page.type(page.field('Customs duty'), '630');
    await page.type(page.field('Import VAT'), '2100');

    const amounts = [...page.element.querySelectorAll(':scope gen-totals dd')].map(({ textContent }) =>
      textContent.trim(),
    );
    expect(amounts).toStrictEqual(['4,751.00', '950.20', '5,701.20', '2,730.00', '8,431.20']);
    expect(page.element.textContent).not.toContain('Not final');
  });

  it.each(['Quantity', 'Unit price', 'VAT rate', 'Customs duty', 'Import VAT'])(
    'are not final with a wrong %s',
    async (label) => {
      await page.type(page.field(label), 'x');

      expect(page.element.textContent).toContain('Not final');
    },
  );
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
  expect(section?.textContent).toContain('Services of the carrier');

  await page.type(page.field('Invoice number'), 'LMP-27-0063');
  await page.type(page.field('Waybill number'), '000063');
  await page.type(page.field('Due date'), '2027-04-06');
  await page.type(page.field('Carrier name'), 'Lantern Moth Parcels');
  await page.type(page.field('Consignee name'), 'Casey Example');
  await page.type(page.field('Description', page.rows()[0]), 'Evening delivery');

  expect(section?.textContent.trim()).toBe('Every important field is filled in.');
});

it('leads the shell to the first error', async () => {
  await page.type(page.field('Waybill number'), 'x');

  page.instance.focusFirstError();

  expect(document.activeElement).toBe(page.field('Waybill number'));
  expect(page.instance.listErrors()).toStrictEqual([['waybillNumber']]);
});

it('fills in every field from a document', async () => {
  const saved = {
    template: 'invoice/dhl-duty/0001',
    currency: 'EUR',
    logo: `data:image/png;base64,${pixel}`,
    invoiceNumber: 'LMP-27-0063',
    senderIataCode: 'XAA',
    customsNumber: 'DECL-63',
    customsDuty: '6.3',
    chargesVatCode: 'P9',
    issueNote: 'Printed at the counter.',
    items: [{ description: 'Storage', unitCost: '9.35', vatRate: '20', vatCode: 'S1', vatCodeName: 'Standard' }],
  };
  page.instance.loadDocument(saved);
  await page.settle();

  expect(page.instance.toDocument()).toStrictEqual(saved);
  expect(page.field('Date of issue').value).toBe('');
});
