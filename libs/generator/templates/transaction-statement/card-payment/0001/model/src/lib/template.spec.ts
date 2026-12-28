import { describe, expect, it } from 'vitest';

import { cardPayment0001 } from '../index';

const required = {
  template: 'transaction-statement/card-payment/0001',
  currency: 'USD',
  bankName: 'Example Bank',
  generatedDate: '2026-12-27',
  valueDate: '2026-12-05',
  amount: '19.99',
};

function present(fields: object): unknown {
  return cardPayment0001.present(cardPayment0001.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = cardPayment0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
  return issues.map(({ path, message }) => `${path.join('.')}: ${message}`);
}

describe('input', () => {
  it('needs the currency, the bank, both dates and the amount', () => {
    const { error } = cardPayment0001.inputSchema.safeParse({ template: required.template });

    expect(problems({})).toStrictEqual([]);
    expect(error?.issues.map(({ path }) => path.join('.'))).toStrictEqual([
      'currency',
      'bankName',
      'generatedDate',
      'valueDate',
      'amount',
    ]);
  });

  it.each([
    { fields: { currency: 'XXX' }, message: 'currency: Must be the code of an active currency, such as "USD"' },
    { fields: { bankName: ' ' }, message: 'bankName: Must not be empty' },
    { fields: { bankName: 'x'.repeat(101) }, message: 'bankName: Must have at most 100 characters' },
    { fields: { copyrightHolder: 'x'.repeat(101) }, message: 'copyrightHolder: Must have at most 100 characters' },
    { fields: { iban: 5 }, message: 'iban: Must be text in quotes' },
    { fields: { cardNumber: 5 }, message: 'cardNumber: Must be text in quotes' },
    { fields: { contacts: {} }, message: 'contacts: Must be a list of contacts in square brackets' },
    {
      fields: { contacts: ['Call us'] },
      message:
        'contacts.0: Must be a contact in curly brackets, such as { "title": "Customer service", "detail": "+00 555 0100" }',
    },
    { fields: { contacts: [{ detail: 'x' }] }, message: 'contacts.0.title: Must be text in quotes' },
  ])('says what is wrong with $fields', ({ fields, message }) => {
    expect(problems(fields)).toStrictEqual([message]);
  });

  it.each(['logo', 'qrImage'])('takes only a real image as %s', (field) => {
    expect(problems({ [field]: 'data:image/png;base64,AAAA' })).toStrictEqual([
      `${field}: Must be a real PNG file; this one is damaged, incomplete or of another type`,
    ]);
  });

  it.each([
    { currency: 'JPY', accepted: '5.00', rejected: '5.5', decimals: 0 },
    { currency: 'USD', accepted: '5.550', rejected: '5.555', decimals: 2 },
    { currency: 'KWD', accepted: '5.555', rejected: '5.5555', decimals: 3 },
  ])('rejects an amount of $rejected in $currency', ({ currency, accepted, rejected, decimals }) => {
    expect(problems({ currency, amount: accepted })).toStrictEqual([]);
    expect(problems({ currency, amount: rejected })).toStrictEqual([
      `amount: Must not have more than ${String(decimals)} decimals, like every amount in ${currency}`,
    ]);
  });

  it('does not count the decimals of a wrong amount', () => {
    expect(problems({ amount: '-5.555' })).toStrictEqual([
      'amount: Must be a number such as 1249.50, without sign or thousands separator',
    ]);
  });
});

it.each([null, [], 'text', { currency: 'USD' }])('rejects the document %j without an exception', (document) => {
  expect(cardPayment0001.inputSchema.safeParse(document).success).toBe(false);
});

describe('IBAN', () => {
  it.each([
    'GB21TEST00000012345678',
    'GB60TEST00000087654321',
    'XX03ABCDEFGHIJKLMNOPQRSTUVWXYZ1234', // of the greatest length
  ])('accepts %s', (iban) => {
    expect(problems({ iban })).toStrictEqual([]);
  });

  it.each([
    { name: 'another check digit', iban: 'GB22TEST00000012345678' },
    { name: 'two swapped digits', iban: 'GB21TEST00000012345687' },
    { name: 'a wrong letter', iban: 'GB21TEXT00000012345678' },
  ])('rejects $name', ({ iban }) => {
    expect(problems({ iban })).toStrictEqual([
      'iban: Must have the right check digits; at least one character of this IBAN is wrong',
    ]);
  });

  it.each(['', 'GB21 TEST 0000 0012 3456 78', 'gb21test00000012345678', '00000012345678', `GB21${'0'.repeat(31)}`])(
    'rejects the form of %j',
    (iban) => {
      expect(problems({ iban })).toStrictEqual([
        'iban: Must be an IBAN in capital letters and digits without spaces, such as "GB21TEST00000012345678"',
      ]);
    },
  );
});

describe('card number', () => {
  it('accepts the first six and the last four digits', () => {
    expect(problems({ cardNumber: '400000******0002' })).toStrictEqual([]);
  });

  it.each(['4000000000000002', '4000 0000 0000 0002', '40000000****0002', '400000******00002', '0002', ''])(
    'rejects %j',
    (cardNumber) => {
      expect(problems({ cardNumber })).toStrictEqual([
        'cardNumber: Must be the first six and the last four digits with six asterisks between them, such as ' +
          '"400000******0002"; a full card number is not accepted',
      ]);
    },
  );
});

describe('presentation', () => {
  it('prints dates and amounts as the original does', () => {
    expect(present({ amount: '1234567.5' })).toMatchObject({
      title: 'Example Bank USD Statement',
      values: { generatedDate: 'Dec 27, 2026', valueDate: 'Dec 5, 2026', amount: '1,234,567.50 USD' },
    });
  });

  it.each([
    { currency: 'JPY', amount: '1234', printed: '1,234.00 JPY' },
    { currency: 'HUF', amount: '1234', printed: '1,234.00 HUF' },
    { currency: 'KWD', amount: '999999999999.5', printed: '999,999,999,999.500 KWD' },
    { currency: 'EUR', amount: '0.05', printed: '0.05 EUR' },
  ])('prints $printed', ({ currency, amount, printed }) => {
    expect(present({ currency, amount })).toMatchObject({ values: { amount: printed } });
  });

  it.each([
    { copyrightHolder: undefined, copyright: '© 2026 Example Bank' },
    { copyrightHolder: ' ', copyright: '© 2026 Example Bank' },
    { copyrightHolder: 'Example Bank Ltd', copyright: '© 2026 Example Bank Ltd' },
  ])('prints $copyright', ({ copyrightHolder, copyright }) => {
    expect(present({ copyrightHolder })).toMatchObject({ values: { copyright } });
  });

  it.each([
    { legalText: ' \n', parts: [] },
    { legalText: 'No link.', parts: ['No link.'] },
    { legalText: 'See [here].', parts: ['See ', { link: 'here' }, '.'] },
    { legalText: '[a][b]', parts: [{ link: 'a' }, { link: 'b' }] },
    { legalText: 'Not [closed, [] empty, [[in]]', parts: ['Not [closed, [] empty, [', { link: 'in' }, ']'] },
  ])('finds the links in $legalText', ({ legalText, parts }) => {
    const expected = parts.map((part) =>
      typeof part === 'string' ? { text: part, isLink: false } : { text: part.link, isLink: true },
    );

    expect(present({ legalText })).toMatchObject({ values: { legalText: expected } });
  });
});
