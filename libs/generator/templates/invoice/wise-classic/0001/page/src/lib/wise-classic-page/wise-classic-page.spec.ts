import { OpenForm, pixel } from '@generator/form/testing';
import { beforeEach, describe, expect, it } from 'vitest';

import { WiseClassicPage } from './wise-classic-page';

const page = new OpenForm(WiseClassicPage);

beforeEach(() => page.open());

describe('amounts', () => {
  it('follow the items although another field is wrong', async () => {
    await page.type(page.field('Tax rate'), '-1');
    await page.type(page.field('Unit cost', page.rows()[0]), '12,5');
    await page.type(page.field('Quantity', page.rows()[0]), '40');

    expect(page.rows()[0]?.textContent).toContain('500');
    expect(page.element.querySelector('dl')?.textContent).toContain('$500.00');
    expect(page.element.textContent).toContain('Not final');
  });

  it('show a discount only when there is one', async () => {
    expect(page.element.querySelector('dl')?.textContent).not.toContain('Discount');
    await page.type(page.field('Unit cost', page.rows()[0]), '10');
    await page.type(page.field('Discount'), '5');

    expect(page.element.querySelector('dl')?.textContent).toContain('-$5.00');
  });

  it('are final although a text is wrong', async () => {
    await page.type(page.field('Description', page.rows()[0]), String.fromCodePoint(1));

    expect(page.element.textContent).toContain('1 value needs correction.');
    expect(page.element.textContent).not.toContain('Not final');
  });
});

it('names the empty important fields', async () => {
  const section = page.element.querySelector('gen-open-points');
  expect(section?.textContent).toContain('Items');

  await page.type(page.field('Your name'), 'Brightwater Widgets LLC');
  await page.type(page.field('Client name'), 'Northfield Test Industries Inc.');
  await page.type(page.field('Invoice number'), 'INV-1');
  await page.type(page.field('Description', page.rows()[0]), 'Widget');
  await page.type(page.field('Account number'), '');
  expect(section?.textContent).toContain('Bank account details');
  expect(page.element.textContent).toContain('Empty. You can continue');

  await page.type(page.field('Account number'), '000000000000');
  expect(section?.textContent.trim()).toBe('Every important field is filled in.');
});

it.each(['Account holder', 'Account number', 'ABA routing number', 'Wire routing number', 'Other bank details'])(
  'needs no other bank field than %s',
  async (label) => {
    const section = page.element.querySelector('gen-open-points');
    await page.type(page.field('Account number'), '');
    expect(section?.textContent).toContain('Bank account details');

    await page.type(page.field(label), '000000000');

    expect(section?.textContent).not.toContain('Bank account details');
    expect(page.element.textContent).not.toContain('Empty. You can continue');
  },
);

describe('for the shell', () => {
  it('writes the document as filled in', async () => {
    await page.type(page.field('Invoice number'), 'INV-1');

    expect(page.instance.toDocument()).toMatchObject({ template: 'invoice/wise-classic/0001', invoiceNumber: 'INV-1' });
    expect(page.instance.listErrors()).toStrictEqual([]);
  });

  it('lists the errors by the rows of the form, and leads to the first', async () => {
    await page.type(page.field('Discount'), 'x');
    await page.type(page.field('Tax rate'), 'x');
    await page.click('Add item');
    await page.type(page.field('Unit cost', page.rows()[1]), 'x');

    expect(page.instance.listErrors()).toStrictEqual([['items', 1, 'unitCost'], ['discount'], ['taxRate']]);
    page.instance.focusFirstError();
    expect(document.activeElement).toBe(page.field('Unit cost', page.rows()[1]));
  });

  it('fills in every field from a document', async () => {
    const saved = {
      template: 'invoice/wise-classic/0001',
      currency: 'EUR',
      settings: { rounding: 'per-line', dateFormat: 'YYYY-MM-DD', banner: true },
      logo: `data:image/png;base64,${pixel}`,
      invoiceNumber: 'INV-1',
      items: [{ description: 'Widget', unitCost: '12.50', quantity: '4' }],
      taxRate: '8.25',
    };
    page.instance.loadDocument(saved);
    await page.settle();

    expect(page.instance.toDocument()).toStrictEqual(saved);
    expect(page.field('Currency').value).toBe('EUR - Euro');
    expect(page.field('Print the Wise banner').checked).toBe(true);
    expect(page.field('Date of issue').value).toBe('');
    expect(page.element.querySelector('img')?.src).toBe(saved.logo);
  });
});
