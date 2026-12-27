import { describe, expect, it } from 'vitest';

import { findCurrencies } from './currencies';

function codes(query: string): string[] {
  return findCurrencies(query).map(({ code }) => code);
}

describe('findCurrencies', () => {
  it('finds a currency by code or name, in any case and without accents', () => {
    expect(codes('huf')).toStrictEqual(['HUF']);
    expect(codes('Forint')).toStrictEqual(['HUF']);
    expect(codes('icelandic krona')).toStrictEqual(['ISK']);
    expect(codes('no such currency')).toStrictEqual([]);
  });

  it('puts a matching code before a matching name', () => {
    expect(codes('us')[0]).toBe('USD');
    expect(codes('us')).toContain('AUD');
  });

  it('lists every currency without a query', () => {
    expect(codes(' ')).toHaveLength(144);
  });
});
