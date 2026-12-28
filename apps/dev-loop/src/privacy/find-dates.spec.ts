// cspell:ignore mayo märz -- months in Spanish and German

import { expect, it } from 'vitest';

import { findDates } from './find-dates.ts';

it.each([
  ['2026-11-23T10:00', ['2026-11-23']],
  ['20261123', ['2026-11-23']],
  ['02/03/2026', ['2026-03-02', '2026-02-03']],
  ['12.05.24', ['2024-05-12', '2024-12-05']],
  ['Nov 23, 2026', ['2026-11-23']],
  ['23rd of November 2026', ['2026-11-23']],
  ['2. März 2026', ['2026-03-02']],
  ['23 de mayo de 2026', ['2026-05-23']],
  ['2026. november 23.', ['2026-11-23']],
  ['1.2.3, 2026-13-40 and 5 items 2026', []],
])('reads the dates of "%s"', (text, dates) => {
  expect(findDates(text)).toStrictEqual(dates);
});
