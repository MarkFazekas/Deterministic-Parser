import { expect, it } from 'vitest';

import { currencyDecimals } from '../index';

it('knows the decimals of every active ISO 4217 currency', () => {
  expect(Object.keys(currencyDecimals)).toHaveLength(155);
  expect(currencyDecimals).toMatchObject({ USD: 2, HUF: 2, JPY: 0, KWD: 3 });
});
