import { OpenForm, pixel } from '@generator/form/testing';
import { beforeEach, describe, expect, it } from 'vitest';

import { WiseWebPage } from './wise-web-page';

const page = new OpenForm(WiseWebPage);

beforeEach(() => page.open());

describe('amounts', () => {
  it('follow the items although another field is wrong', async () => {
    await page.type(page.field('Shipping'), '-1');
    await page.type(page.field('Unit cost', page.rows()[0]), '12,5');
    await page.type(page.field('Quantity', page.rows()[0]), '40');

    expect(page.rows()[0]?.textContent).toContain('500');
    expect(page.element.querySelector('dl')?.textContent).toContain('US$ 500');
    expect(page.element.textContent).toContain('Not final');
  });

  it('show a discount only when there is one', async () => {
    expect(page.element.querySelector('dl')?.textContent).not.toContain('Discount');
    await page.type(page.field('Unit cost', page.rows()[0]), '10');
    await page.type(page.field('Discount'), '5');

    expect(page.element.querySelector('dl')?.textContent).toContain('$ -5');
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

  await page.type(page.field('From'), 'Brightwater Widgets LLC');
  await page.type(page.field('Billed to'), 'Northfield Test Industries Inc.');
  await page.type(page.field('Invoice number'), 'INV-1');
  await page.type(page.field('Bank account details'), 'Example Bank');
  await page.type(page.field('Description', page.rows()[0]), 'Widget');
  expect(section?.textContent.trim()).toBe('Every important field is filled in.');
});

describe('a due date before the date of issue', () => {
  it('gets a warning that blocks nothing', async () => {
    await page.type(page.field('Date of issue'), '2026-11-03');
    await page.type(page.field('Due date'), '2026-11-03');
    expect(page.element.textContent).not.toContain('Before the date of issue');

    await page.type(page.field('Due date'), '2026-11-01');
    expect(page.element.textContent).toContain('Before the date of issue');
    expect(page.element.textContent).toContain('Prints as 01/11/2026 (1 November 2026)');
    expect(page.instance.listErrors()).toStrictEqual([]);
  });

  it.each(['0002-12-27', '0020-12-27', '0202-12-27'])(
    'gets none while its year is typed, as in %s',
    async (dueDate) => {
      await page.type(page.field('Date of issue'), '2026-11-03');
      await page.type(page.field('Due date'), dueDate);

      expect(page.element.textContent).toContain('December');
      expect(page.element.textContent).not.toContain('Before the date of issue');
    },
  );

  it('gets none while one of the dates is missing', async () => {
    await page.type(page.field('Due date'), '');
    expect(page.element.textContent).not.toContain('Before the date of issue');

    await page.type(page.field('Due date'), '2020-01-01');
    await page.type(page.field('Date of issue'), '');
    expect(page.element.textContent).not.toContain('Before the date of issue');
  });
});

describe('for the shell', () => {
  it('writes the document as filled in', async () => {
    await page.type(page.field('Invoice number'), 'INV-1');

    expect(page.instance.toDocument()).toMatchObject({ template: 'invoice/wise-web/0001', invoiceNumber: 'INV-1' });
    expect(page.instance.listErrors()).toStrictEqual([]);
  });

  it('lists the errors by the rows of the form, and leads to the first', async () => {
    await page.type(page.field('Shipping'), 'x');
    await page.type(page.field('Tax rate'), 'x');
    await page.click('Add item');
    await page.type(page.field('Unit cost', page.rows()[1]), 'x');

    expect(page.instance.listErrors()).toStrictEqual([['items', 1, 'unitCost'], ['taxRate'], ['shipping']]);
    page.instance.focusFirstError();
    expect(document.activeElement).toBe(page.field('Unit cost', page.rows()[1]));
  });

  it('fills in every field from a document', async () => {
    const saved = {
      template: 'invoice/wise-web/0001',
      currency: 'EUR',
      settings: { rounding: 'per-line', dateFormat: 'YYYY-MM-DD' },
      logo: `data:image/png;base64,${pixel}`,
      invoiceNumber: 'INV-1',
      items: [{ description: 'Widget', unitCost: '12.50', quantity: '4' }],
      taxRate: '8.25',
    };
    page.instance.loadDocument(saved);
    await page.settle();

    expect(page.instance.toDocument()).toStrictEqual(saved);
    expect(page.field('Currency').value).toBe('EUR - Euro');
    expect(page.field('Unit cost', page.rows()[0]).value).toBe('12.50');
    expect(page.field('Date of issue').value).toBe('');
    expect(page.element.querySelector('img')?.src).toBe(saved.logo);
  });
});
