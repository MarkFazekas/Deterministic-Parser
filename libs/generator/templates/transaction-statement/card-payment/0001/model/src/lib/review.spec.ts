import { describe, expect, it } from 'vitest';

import { reviewStatement, type StatementDraft } from '../index';

const empty: StatementDraft = {
  template: 'transaction-statement/card-payment/0001',
  currency: 'JPY',
  bankName: '',
  generatedDate: '',
  valueDate: '',
  amount: '',
};
const complete: StatementDraft = {
  ...empty,
  bankName: 'Example Bank',
  generatedDate: '2026-12-27',
  valueDate: '2026-12-05',
  amount: '1234',
};

describe('the review of a statement', () => {
  it('formats the dates and the amount of a complete one', () => {
    expect(reviewStatement(complete)).toStrictEqual({
      problems: [],
      printed: { generatedDate: 'Dec 27, 2026', valueDate: 'Dec 5, 2026', amount: '1,234.00 JPY' },
    });
  });

  it('asks for what an empty one needs, not for its format', () => {
    expect(reviewStatement(empty)).toStrictEqual({
      problems: ['bankName', 'generatedDate', 'valueDate', 'amount'].map((field) => ({
        path: [field],
        message: 'Must not be empty',
      })),
      printed: { generatedDate: '', valueDate: '', amount: '' },
    });
  });

  it.each(['GB22TEST00000012345678', 'GB21'])(
    'reports every wrong value beside the IBAN %s, and still formats the others',
    (iban) => {
      const { problems, printed } = reviewStatement({
        ...complete,
        bankName: '',
        amount: '5.5',
        iban,
        contacts: [{ title: String.fromCodePoint(1) }],
      });

      expect(problems.map(({ path }) => path.join('.'))).toStrictEqual([
        'bankName',
        'iban',
        'contacts.0.title',
        'amount',
      ]);
      expect(printed).toStrictEqual({ generatedDate: 'Dec 27, 2026', valueDate: 'Dec 5, 2026', amount: '' });
    },
  );

  it('counts the decimals of the amount although every other field is wrong', () => {
    const control = String.fromCodePoint(1);
    const wrong = Object.fromEntries(
      [...Object.keys(complete), 'logo', 'qrImage', 'iban', 'cardNumber', 'address', 'contacts'].map((field) => [
        field,
        field === 'contacts' ? [{ title: control }] : control,
      ]),
    );
    const { problems } = reviewStatement({ ...wrong, currency: 'USD', amount: '5.555' } as StatementDraft);

    expect(problems).toContainEqual({
      path: ['amount'],
      message: 'Must not have more than 2 decimals, like every amount in USD',
    });
  });

  it('does not repeat a full card number', () => {
    const { problems } = reviewStatement({ ...complete, cardNumber: '4000001234560002' });

    expect(problems).toHaveLength(1);
    expect(JSON.stringify(problems)).not.toContain('123456');
  });
});
