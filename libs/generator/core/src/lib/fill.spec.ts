import { formatTemplateId } from '@generator/shared';
import { HtmlValidate } from 'html-validate/node';
import { describe, expect, it, vi } from 'vitest';

import { fillDocument, listTemplates, type Problem } from '../index';

const minimal = { template: 'invoice/wise-web/0001', currency: 'USD' };
// One pixel; the tests of the model cover what counts as an image.
const logo =
  'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==';
const full = {
  ...minimal,
  logo,
  invoiceNumber: 'INV-2026-0417',
  purchaseOrder: 'PO-88231',
  issueDate: '2026-12-27',
  dueDate: '2027-01-11',
  companyDetails: 'Brightwater Widgets LLC\nbilling@brightwater.example.com',
  billTo: 'Northfield Test Industries Inc.\n200 Sample Avenue',
  items: [
    { description: 'Blue widget', unitCost: '12.50', quantity: '40' },
    { description: 'Rounding check item', unitCost: '10.555', quantity: '3' },
  ],
  discount: '50',
  taxRate: '8.25',
  shipping: '24.90',
  terms: 'Payment is due within 15 days.',
  bankDetails: 'Example Bank (fictional)\nAccount number: 000000000000',
};

function fill(document: unknown): string {
  const outcome = fillDocument(document);
  if (!outcome.ok) {
    throw new Error(JSON.stringify(outcome.problems));
  }
  return outcome.html;
}

function problems(document: unknown): readonly Problem[] {
  const outcome = fillDocument(document);
  return outcome.ok ? [] : outcome.problems;
}

/** The lines of text that a reader sees; the values in these tests need no unescaping. */
function printedLines(html: string): string[] {
  return html
    .slice(html.indexOf('<body>'))
    .split(/[<\n]/)
    .map((line) => line.slice(line.indexOf('>') + 1).trim())
    .filter((line) => line !== '');
}

describe('a filled Wise Web invoice', () => {
  it('prints every label and value in the order of the original', () => {
    expect(printedLines(fill(full))).toStrictEqual([
      'Invoice',
      'INVOICE NUMBER',
      'INV-2026-0417',
      'DATE OF ISSUE',
      '27/12/2026',
      'DUE DATE',
      '11/01/2027',
      'BILLED TO',
      'Northfield Test Industries Inc.',
      '200 Sample Avenue',
      'FROM',
      'Brightwater Widgets LLC',
      'billing@brightwater.example.com',
      'PURCHASE ORDER',
      'PO-88231',
      'Description',
      'Unit cost',
      'QTY',
      'Amount',
      'Blue widget',
      '12.5',
      '40',
      '500',
      'Rounding check item',
      '10.555',
      '3',
      '31.665',
      'TERMS',
      'Payment is due within 15 days.',
      'SUBTOTAL',
      '$ 531.67',
      'DISCOUNT',
      '$ -50',
      '(TAX RATE)',
      '8.25 %',
      'TAX',
      '$ 39.74',
      'SHIPPING',
      '$ 24.90',
      'INVOICE TOTAL',
      'US$ 546.30',
      'BANK ACCOUNT DETAILS',
      'Example Bank (fictional)',
      'Account number: 000000000000',
    ]);
  });

  it('drops the labels of empty terms and bank details and keeps the others', () => {
    expect(printedLines(fill({ ...minimal, terms: ' \n' }))).toStrictEqual([
      'Invoice',
      'INVOICE NUMBER',
      'DATE OF ISSUE',
      'DUE DATE',
      'BILLED TO',
      'FROM',
      'PURCHASE ORDER',
      'Description',
      'Unit cost',
      'QTY',
      'Amount',
      'SUBTOTAL',
      '$ 0',
      '(TAX RATE)',
      '0 %',
      'TAX',
      '$ 0',
      'SHIPPING',
      '$ 0',
      'INVOICE TOTAL',
      'US$ 0',
    ]);
  });

  it('has an image only with a logo', () => {
    expect(fill(full)).toContain(`<img class="logo" src="${logo}" alt="Logo">`);
    expect(fill(minimal)).not.toContain('<img');
  });

  it('carries the invoice number in its title', () => {
    expect(fill(full)).toContain('<title>Invoice INV-2026-0417</title>');
  });

  it.each([400, 700])('inlines the free font with weight %i as WOFF2', (weight) => {
    // `d09GMg` is the signature `wOF2` in Base64.
    expect(fill(minimal)).toContain(
      `font-family: "Arimo"; font-weight: ${String(weight)}; src: url("data:font/woff2;base64,d09GMg`,
    );
  });

  it('can hide an installed Arial behind the bundled font', () => {
    const outcome = fillDocument(minimal, { bundledFontsOnly: true });
    const html = outcome.ok ? outcome.html : '';

    expect(html.match(/@font-face { font-family: "Arial"/g)).toHaveLength(2);
    expect(html).not.toContain('"Arimo"');
  });

  it('does not depend on the clock or the locale of the machine', () => {
    vi.useFakeTimers({ now: 0 });
    const early = fill(full);
    vi.setSystemTime('2030-06-15');
    const late = fill(full);
    vi.useRealTimers();

    expect(late).toBe(early);
  });
});

describe('the HTML', () => {
  it.each([
    { name: 'minimal', document: minimal },
    { name: 'full', document: full },
  ])('of the $name invoice is valid', async ({ document }) => {
    const report = await new HtmlValidate({ extends: ['html-validate:standard'] }).validateString(fill(document));

    expect(report.results.flatMap(({ messages }) => messages)).toStrictEqual([]);
  });

  it('has no script, event handler or address to load from', () => {
    const html = fill(full);

    expect(html).not.toMatch(/<(?:script|link|iframe|object|embed|base|meta http)/i);
    expect(html).not.toMatch(/\s(?:on\w+|href|srcset|style)=/i);
    expect(html).not.toMatch(/\ssrc=(?!"data:image\/png;base64,)/i);
    expect(html).not.toMatch(/@import|url\((?!"data:)/i);
    expect(html).not.toMatch(/https?:|javascript:/i);
  });
});

describe('hostile text', () => {
  const hostile = `<script>alert("1")</script><img src=x onerror='a()'>{{ total }}{% if %}</style>&amp;`;
  const escaped =
    '&lt;script&gt;alert(&#34;1&#34;)&lt;/script&gt;&lt;img src=x onerror=&#39;a()&#39;&gt;{{ total }}{% if %}&lt;/style&gt;&amp;amp;';

  it.each([
    { field: 'invoiceNumber', count: 2 }, // also in the title
    { field: 'purchaseOrder', count: 1 },
    { field: 'companyDetails', count: 1 },
    { field: 'billTo', count: 1 },
    { field: 'terms', count: 1 },
    { field: 'bankDetails', count: 1 },
  ])('in $field stays plain text', ({ field, count }) => {
    const html = fill({ ...full, [field]: hostile });

    expect(html).not.toContain('<script');
    expect(html.split(escaped)).toHaveLength(count + 1);
  });

  it('in a description stays plain text', () => {
    const html = fill({ ...full, items: [{ description: hostile, unitCost: '100', quantity: '1' }] });

    expect(html).toContain(`<td><span>${escaped}</span></td>`);
  });
});

describe('problems', () => {
  it.each([undefined, null, 'text', []])('reports %j as no document', (document) => {
    expect(problems(document)).toMatchObject([{ path: [] }]);
  });

  it('reports a missing template name', () => {
    expect(fillDocument({})).toStrictEqual({
      ok: false,
      reason: 'invalid-input',
      problems: [{ path: ['template'], message: 'Must be the name of a template, such as "invoice/wise-web/0001"' }],
    });
  });

  it('tells an unknown template from invalid input and lists the valid ones', () => {
    const validTemplates = listTemplates()
      .map((template) => formatTemplateId(template))
      .join(', ');
    const message = `Unknown template "invoice/other/0001". Valid templates: ${validTemplates}`;

    expect(fillDocument({ template: 'invoice/other/0001' })).toStrictEqual({
      ok: false,
      reason: 'unknown-template',
      problems: [{ path: ['template'], message }],
    });
  });

  it('reports every problem with the path of its field', () => {
    const document = {
      ...minimal,
      currency: undefined,
      issueDate: 'today',
      items: [{ unitCost: '1', quantity: 2, price: '1' }],
      invoiceNo: '1',
      __proto: '1',
    };

    expect(problems(document)).toStrictEqual([
      { path: ['currency'], message: 'Must be the code of a supported currency, such as "USD"' },
      { path: ['issueDate'], message: 'Must be an existing date in the form "2026-12-27"' },
      { path: ['items', 0, 'quantity'], message: expect.stringContaining('Must be a decimal') as string },
      { path: ['items', 0, 'price'], message: 'Unknown field' },
      { path: ['invoiceNo'], message: 'Unknown field' },
      { path: ['__proto'], message: 'Unknown field' },
    ]);
  });
});
