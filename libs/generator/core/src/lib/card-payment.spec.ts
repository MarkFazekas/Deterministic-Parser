import { HtmlValidate } from 'html-validate/node';
import { describe, expect, it } from 'vitest';

import { describeInput, fillDocument } from '../index';

const template = 'transaction-statement/card-payment/0001';
const minimal = {
  template,
  currency: 'EUR',
  bankName: 'Example Bank',
  generatedDate: '2026-12-27',
  valueDate: '2026-12-05',
  amount: '1234.5',
};
// One pixel; the tests of the shared schema cover what counts as an image.
const image =
  'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==';
const full = {
  ...minimal,
  logo: image,
  accountHolder: 'Alex Sample',
  address: '12 Sample Street\n12345\nExample Town',
  county: 'Sample County',
  iban: 'GB21TEST00000012345678',
  bic: 'TESTGB21',
  accountNumber: '00000012345678',
  merchant: 'Example Books',
  paidTo: 'EXAMPLE BOOKS, Example Town, GBR',
  cardNumber: '400000******0002',
  authorizationCode: 'A1B2C3',
  qrImage: image,
  contacts: [{ title: 'Customer service', detail: '+00 555 0100' }, { title: 'Visit a branch' }],
  legalText: 'Not a real bank, see [here].',
  copyrightHolder: 'Example Bank Ltd',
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

describe('a filled Card Payment statement', () => {
  it('prints every label and value in reading order', () => {
    expect(printedLines(fill(full))).toStrictEqual([
      'EUR Statement',
      'Generated on Dec 27, 2026',
      'Alex Sample',
      '12 Sample Street',
      '12345',
      'Example Town',
      'Sample County',
      'IBAN',
      'GB21TEST00000012345678',
      'BIC',
      'TESTGB21',
      'Account Number',
      '00000012345678',
      'Transaction',
      'Value date',
      'Description',
      'Money out',
      'Dec 5, 2026',
      'Example Books',
      'To: EXAMPLE BOOKS, Example Town, GBR',
      'Card: 400000******0002',
      'Authorization code: A1B2C3',
      '1,234.50 EUR',
      'Customer service',
      '+00 555 0100',
      'Visit a branch',
      'Not a real bank, see',
      'here',
      '.',
      '© 2026 Example Bank Ltd',
    ]);
  });

  it('prints no label and no element of a field that was left out', () => {
    const html = fill({ ...minimal, address: ' \n', legalText: ' ' });

    expect(printedLines(html)).toStrictEqual([
      'Example Bank',
      'EUR Statement',
      'Generated on Dec 27, 2026',
      'Transaction',
      'Value date',
      'Description',
      'Money out',
      'Dec 5, 2026',
      '1,234.50 EUR',
      '© 2026 Example Bank',
    ]);
    expect(html).not.toMatch(/<(?:img|dl|ul|li|span)|class="(?:detail|legal|name)"/);
  });

  it('prints the images instead of the name of the bank', () => {
    const html = fill(full);

    expect(html).toContain(`<img class="logo" src="${image}" alt="Example Bank">`);
    expect(html).toContain(`<img class="qr" src="${image}" alt="QR code">`);
    expect(html).not.toContain('class="bank-name"');
  });

  it('brings only the regular Roboto, from which the browser makes the bold text', () => {
    expect(fill(minimal).match(/@font-face {[^;]*;[^;]*;/g)).toStrictEqual([
      '@font-face { font-family: "Roboto"; font-weight: 400;',
    ]);
  });
});

describe('the HTML', () => {
  it.each([
    { name: 'minimal', document: minimal },
    { name: 'full', document: full },
  ])('of the $name statement is valid', async ({ document }) => {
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
  const hostile = `<script>alert("1")</script><img src=x onerror='a()'>{{ iban }}{% if %}</style>&amp;`;
  const escaped =
    '&lt;script&gt;alert(&#34;1&#34;)&lt;/script&gt;&lt;img src=x onerror=&#39;a()&#39;&gt;{{ iban }}{% if %}&lt;/style&gt;&amp;amp;';

  it.each([
    { field: 'bankName', value: hostile, count: 2 }, // the title and the logo
    { field: 'accountHolder', value: hostile, count: 1 },
    { field: 'address', value: hostile, count: 1 },
    { field: 'county', value: hostile, count: 1 },
    { field: 'bic', value: hostile, count: 1 },
    { field: 'accountNumber', value: hostile, count: 1 },
    { field: 'merchant', value: hostile, count: 1 },
    { field: 'paidTo', value: hostile, count: 1 },
    { field: 'authorizationCode', value: hostile, count: 1 },
    { field: 'contacts', value: [{ title: hostile, detail: hostile }], count: 2 },
    { field: 'legalText', value: `${hostile}[${hostile}]`, count: 2 },
    { field: 'copyrightHolder', value: hostile, count: 1 },
  ])('in $field stays plain text', ({ field, value, count }) => {
    const html = fill({ ...full, [field]: value });

    expect(html).not.toContain('<script');
    expect(html.split(escaped)).toHaveLength(count + 1);
  });
});

it('describes every field of the input', () => {
  const outcome = describeInput(template);
  const { required, properties } = (outcome.ok ? outcome.jsonSchema : {}) as {
    required: string[];
    properties: Record<string, { description?: string }>;
  };

  expect(required).toStrictEqual(['template', 'currency', 'bankName', 'generatedDate', 'valueDate', 'amount']);
  expect(Object.keys(properties)).toStrictEqual(expect.arrayContaining(Object.keys(full)));
  expect(Object.values(properties).filter(({ description }) => description === undefined)).toStrictEqual([]);
});
