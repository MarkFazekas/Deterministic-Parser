import { cardPayment0001 } from '@generator/transaction-statement-card-payment-0001-model';
import { describe, expect, it } from 'vitest';

import { createStatement, fromDocument, type SavedStatement, type StatementData, toDocument } from './statement-data';

const start = createStatement(new Date(2026, 11, 27, 23, 59));

const smallest: SavedStatement = {
  template: 'transaction-statement/card-payment/0001',
  currency: 'JPY',
  bankName: 'Example Bank',
  generatedDate: '2026-12-27',
  valueDate: '2026-12-05',
  amount: '1234',
};

describe('a new statement', () => {
  it('has the local date and US dollar', () => {
    expect(start).toMatchObject({ generatedDate: '2026-12-27', valueDate: '2026-12-27', currency: 'USD' });
  });

  it('makes a document that lacks only the bank and the amount', () => {
    const { error } = cardPayment0001.inputSchema.safeParse(toDocument(start));

    expect(error?.issues.map(({ path }) => path)).toStrictEqual([['bankName'], ['amount']]);
  });
});

describe('the document of a filled form', () => {
  it('has every field, with the values in the format of the input document', () => {
    const data: StatementData = {
      ...start,
      bankName: 'Example Bank',
      logo: 'data:image/png;base64,AAAA',
      accountHolder: 'Alex Sample',
      address: '12 Sample Street\nExample Town',
      county: 'Sample County',
      iban: 'gb21 test 0000 0012 3456 78',
      bic: 'TESTGB21',
      accountNumber: '00000012345678',
      merchant: 'Example Books',
      amount: ' 1234,5 ',
      paidTo: 'EXAMPLE BOOKS, Example Town, GBR',
      cardNumber: '4000 00** **** 0002',
      authorizationCode: 'A1B2C3',
      qrImage: 'data:image/png;base64,BBBB',
      contacts: [
        { title: 'Customer service', detail: '+00 555 0100' },
        { title: 'Visit a branch', detail: '' },
      ],
      legalText: 'See our terms [here].',
      copyrightHolder: 'Example Bank Ltd',
    };

    expect(toDocument(data)).toStrictEqual({
      ...data,
      template: 'transaction-statement/card-payment/0001',
      iban: 'GB21TEST00000012345678',
      amount: '1234.5',
      cardNumber: '400000******0002',
      contacts: [{ title: 'Customer service', detail: '+00 555 0100' }, { title: 'Visit a branch' }],
    });
  });

  it.each(['400000******0002', '400000xxxxxx0002', '400000••••••0002', '400000…0002'])(
    'hides the middle of the card number %s',
    (cardNumber) => {
      expect(toDocument({ ...start, cardNumber }).cardNumber).toBe('400000******0002');
    },
  );

  it.each(['4000001234560002', '40000000****0002', '0002'])(
    'leaves the card number %s to be reported',
    (cardNumber) => {
      expect(toDocument({ ...start, cardNumber }).cardNumber).toBe(cardNumber);
    },
  );
});

describe('the form of a saved document', () => {
  it('leaves empty what the document leaves out, and gives the same document again', () => {
    expect(fromDocument(smallest)).toStrictEqual({
      ...start,
      currency: 'JPY',
      bankName: 'Example Bank',
      valueDate: '2026-12-05',
      amount: '1234',
    });
    expect(toDocument(fromDocument(smallest))).toStrictEqual(smallest);
  });

  it('keeps every contact, also an empty one, because it is printed', () => {
    const contacts = [{ title: '' }, { title: 'Visit a branch', detail: 'Open on every weekday' }];

    expect(toDocument(fromDocument({ ...smallest, contacts })).contacts).toStrictEqual(contacts);
  });
});
