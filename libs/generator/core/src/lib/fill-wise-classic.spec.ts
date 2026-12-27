import { HtmlValidate } from 'html-validate/node';
import { describe, expect, it } from 'vitest';

import { fillDocument } from '../index';

const minimal = { template: 'invoice/wise-classic/0001', currency: 'USD' };
const logo =
  'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==';
const texts = {
  sellerName: 'Brightwater Widgets LLC',
  sellerAddress: '14 Example Street\nSample City',
  sellerPhone: '555-0100',
  sellerEmail: 'billing@brightwater.example.com',
  sellerWebsite: 'www.brightwater.example.com',
  clientName: 'Northfield Test Industries Inc.',
  clientAddress: '200 Sample Avenue\nTest Springs',
  clientPhone: '555-0199',
  invoiceNumber: 'INV-2026-0417',
  terms: 'Payment is due within 15 days.',
  accountHolder: 'Brightwater Widgets',
  accountNumber: '000000000000',
  abaRoutingNumber: '000000000',
  wireRoutingNumber: '000000001',
  otherBankDetails: 'Example Bank (fictional)\nIBAN: XX00 0000',
};
const full = {
  ...minimal,
  ...texts,
  settings: { banner: true },
  logo,
  issueDate: '2026-12-27',
  items: [
    { description: 'Blue widget', unitCost: '12.50', quantity: '40' },
    { description: 'Rounding check item', unitCost: '10.555', quantity: '3' },
  ],
  discount: '50',
  taxRate: '8.25',
};

function fill(document: unknown): string {
  const outcome = fillDocument(document);
  if (!outcome.ok) {
    throw new Error(JSON.stringify(outcome.problems));
  }
  return outcome.html;
}

/** The lines of text that a reader sees; the values in these tests need no unescaping. */
function printedLines(html: string): string[] {
  return html
    .slice(html.indexOf('<body>'))
    .split(/[<\n]/)
    .map((line) => line.slice(line.indexOf('>') + 1).trim())
    .filter((line) => line !== '');
}

const labels = [
  'BILLED TO',
  'Invoice',
  'INVOICE NUMBER',
  'DATE OF ISSUE',
  'DESCRIPTION',
  'UNIT COST',
  'QTY/HR RATE',
  'AMOUNT',
  'SUBTOTAL',
  '$0.00',
  '(TAX RATE)',
  '0%',
  'TAX',
  '$0.00',
  'INVOICE TOTAL',
  '$0.00',
];

describe('a filled Wise Classic invoice', () => {
  it('prints every label and value in reading order', () => {
    expect(printedLines(fill(full))).toStrictEqual([
      'Brightwater Widgets LLC',
      '14 Example Street',
      'Sample City',
      '555-0100',
      'billing@brightwater.example.com',
      'www.brightwater.example.com',
      'BILLED TO',
      'Northfield Test Industries Inc.',
      '200 Sample Avenue',
      'Test Springs',
      '555-0199',
      'Invoice',
      'INVOICE NUMBER',
      'INV-2026-0417',
      'DATE OF ISSUE',
      '12/27/2026',
      'DESCRIPTION',
      'UNIT COST',
      'QTY/HR RATE',
      'AMOUNT',
      'Blue widget',
      '$12.50',
      '40',
      '$500.00',
      'Rounding check item',
      '$10.555',
      '3',
      '$31.67',
      'SUBTOTAL',
      '$531.67',
      'DISCOUNT',
      '-$50.00',
      '(TAX RATE)',
      '8.25%',
      'TAX',
      '$39.74',
      'INVOICE TOTAL',
      '$521.41',
      'TERMS',
      'Payment is due within 15 days.',
      'BANK ACCOUNT DETAILS',
      'Account holder: Brightwater Widgets',
      'Account number: 000000000000',
      'ABA rtn: 000000000',
      'Wire rtn: 000000001',
      'Example Bank (fictional)',
      'IBAN: XX00 0000',
      'Send money abroad with Wise.',
    ]);
  });

  it('drops the labels of empty terms and bank details, and the banner, and keeps the others', () => {
    expect(printedLines(fill({ ...minimal, terms: ' \n', accountNumber: ' ' }))).toStrictEqual(labels);
  });

  it.each([
    { field: 'accountHolder', line: 'Account holder: 7' },
    { field: 'accountNumber', line: 'Account number: 7' },
    { field: 'abaRoutingNumber', line: 'ABA rtn: 7' },
    { field: 'wireRoutingNumber', line: 'Wire rtn: 7' },
    { field: 'otherBankDetails', line: '7' },
  ])('prints $field without lines for the empty bank details', ({ field, line }) => {
    expect(printedLines(fill({ ...minimal, [field]: '7' }))).toStrictEqual([...labels, 'BANK ACCOUNT DETAILS', line]);
  });

  it('prints the logo of the seller, and that of Wise only in the banner', () => {
    expect(fill({ ...minimal, logo })).toContain(`<img class="logo" src="${logo}" alt="Logo">`);
    expect(fill(minimal)).not.toContain('<img');
    expect(fill({ ...minimal, settings: { banner: true } })).toMatch(
      /<footer>\s*<p>Send money abroad with Wise\.<\/p>\s*<img src="data:image\/svg\+xml;base64,[^"]+" alt="Wise">\s*<\/footer>/,
    );
  });

  it('hides an installed Arial behind the bundled font but keeps the name of Roboto, which is free', () => {
    const outcome = fillDocument(minimal, { bundledFontsOnly: true });
    const html = outcome.ok ? outcome.html : '';

    expect(Array.from(html.matchAll(/@font-face { font-family: "(\w+)"/g), ([, family]) => family)).toStrictEqual([
      'Arial',
      'Arial',
      'Roboto',
    ]);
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
    expect(html).not.toMatch(/\ssrc=(?!"data:image\/(?:png|svg\+xml);base64,)/i);
    expect(html).not.toMatch(/@import|url\((?!"data:)/i);
    expect(html).not.toMatch(/https?:|javascript:/i);
  });
});

describe('hostile text', () => {
  const hostile = `<script>alert("1")</script><img src=x onerror='a()'>{{ total }}{% if %}</style>&amp;`;
  const escaped =
    '&lt;script&gt;alert(&#34;1&#34;)&lt;/script&gt;&lt;img src=x onerror=&#39;a()&#39;&gt;{{ total }}{% if %}&lt;/style&gt;&amp;amp;';

  it.each(Object.keys(texts))('in %s stays plain text', (field) => {
    const html = fill({ ...full, [field]: hostile });

    expect(html).not.toContain('<script');
    // The number of the invoice is also in the title.
    expect(html.split(escaped)).toHaveLength(field === 'invoiceNumber' ? 3 : 2);
  });

  it('in a description stays plain text', () => {
    expect(fill({ ...minimal, items: [{ description: hostile }] })).toContain(`<td>${escaped}</td>`);
  });
});
