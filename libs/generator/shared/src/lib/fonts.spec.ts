import { expect, it } from 'vitest';

import { arimo } from './arimo';
import { dejaVuSans } from './dejavu-sans';
import { inter } from './inter';
import { openSans, openSansSemiBold } from './open-sans';
import { robotoRegular } from './roboto';

it('has a WOFF2 file of its own for each font and weight', () => {
  const fonts = [...arimo, ...dejaVuSans, ...inter, ...openSans, openSansSemiBold, robotoRegular];

  // The Base64 of the signature "wOF2".
  expect(fonts.filter(({ woff2 }) => !woff2.startsWith('d09GMg'))).toStrictEqual([]);
  expect(new Set(fonts.map(({ woff2 }) => woff2)).size).toBe(fonts.length);
  expect(new Set(fonts.map(({ family, weight }) => `${family} ${String(weight)}`)).size).toBe(fonts.length);
});
