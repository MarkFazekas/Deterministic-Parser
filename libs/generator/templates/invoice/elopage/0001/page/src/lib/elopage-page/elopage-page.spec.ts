import { OpenForm, pixel } from '@generator/form/testing';
import { beforeEach, describe, expect, it } from 'vitest';

import { ElopagePage } from './elopage-page';

const page = new OpenForm(ElopagePage);

beforeEach(() => page.open());

describe('amounts', () => {
  it('follow the items although another field is wrong', async () => {
    await page.type(page.field('VAT rate'), '-1');
    await page.type(page.field('Net unit cost', page.rows()[0]), '12,5');
    await page.type(page.field('Quantity', page.rows()[0]), '40');

    expect(page.rows()[0]?.textContent).toContain('500,00 €');
    expect(page.element.querySelector('dl')?.textContent).toContain('500,00 €');
    expect(page.element.textContent).toContain('Not final');
  });

  it('are unknown for an item with a wrong number, and final although a text is wrong', async () => {
    await page.type(page.field('Transaction ID'), String.fromCodePoint(1));
    expect(page.element.textContent).not.toContain('Not final');

    await page.type(page.field('Quantity', page.rows()[0]), 'x');
    expect(page.element.querySelector('.amount-value')?.textContent).toBe('–');
    expect(page.element.textContent).toContain('Not final');
  });
});

describe('items', () => {
  it('can be added and removed, with the focus on the next one', async () => {
    await page.click('Add item');
    expect(page.rows()).toHaveLength(2);
    expect(document.activeElement).toBe(page.field('Description', page.rows()[1]));

    await page.click('Remove item 1');
    expect(document.activeElement).toBe(page.field('Description', page.rows()[0]));
    await page.click('Remove item 1');
    expect(page.rows()).toHaveLength(0);
    expect(document.activeElement).toBe(page.button('Add item'));
  });

  it('say how their date prints', async () => {
    await page.type(page.field('Performance date', page.rows()[0]), '2026-12-27');
    await page.type(page.field('Format of the other dates'), 'DD.MM.YYYY');

    expect(page.rows()[0]?.textContent).toContain('Prints as 27.12.2026 (27 December 2026)');
  });
});

it('says how the last change of the payment prints once it has a day', async () => {
  await page.type(page.field('Time of the last change'), '09:05');
  expect(page.element.textContent).not.toContain('Prints as 09:05');

  await page.type(page.field('Last change of the payment'), '2026-12-27');
  expect(page.element.textContent).toContain('Prints as December 27, 2026 09:05 (27 December 2026)');
});

it('names the empty important fields', async () => {
  const section = page.element.querySelector('gen-open-points');
  expect(section?.textContent).toContain('Items');

  await page.type(page.field('Your name'), 'Brightwater Courses Ltd');
  await page.type(page.field('Customer name'), 'Northfield Test Industries Inc.');
  await page.type(page.field('Invoice number'), 'INV-1');
  await page.type(page.field('Description', page.rows()[0]), 'Course');

  expect(section?.textContent.trim()).toBe('Every important field is filled in.');
});

describe('for the shell', () => {
  it('lists the errors in the order of the form, and leads to the first', async () => {
    await page.type(page.field('VAT rate there'), '20');
    await page.type(page.field('Discount code', page.rows()[0]), 'SPRING10');

    expect(page.instance.listErrors()).toStrictEqual([['items', 0, 'discountCode'], ['reverseChargeRate']]);
    page.instance.focusFirstError();
    expect(document.activeElement).toBe(page.field('Discount code', page.rows()[0]));
  });

  it('fills in every field from a document', async () => {
    const saved = {
      template: 'invoice/elopage/0001',
      currency: 'USD',
      settings: { language: 'de', dateFormat: 'DD.MM.YYYY', footer: false },
      kind: 'cancellation',
      logo: `data:image/png;base64,${pixel}`,
      cancelledInvoiceNumber: 'INV-1',
      items: [{ description: 'Course', unitCost: '12.50', quantity: '4', discount: '2', discountCode: 'SPRING10' }],
      taxRate: '19',
    };
    page.instance.loadDocument(saved);
    await page.settle();

    expect(page.instance.toDocument()).toStrictEqual(saved);
    expect(page.field('Kind').value).toBe('cancellation');
    expect(page.field('Language of the labels').value).toBe('de');
    expect(page.field('Print the request to pay and the page number').checked).toBe(false);
    expect(page.element.querySelector('img')?.src).toBe(saved.logo);
  });
});
