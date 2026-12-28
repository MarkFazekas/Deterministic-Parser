// cspell:ignore mayo märz -- months in Spanish and German

import { expect, it } from 'vitest';

import { findDates } from './find-dates.ts';

it.each([
  ['2026-11-02T10:00', ['2026-11-02']],
  ['20261102', ['2026-11-02']],
  ['02/03/2026', ['2026-03-02', '2026-02-03']],
  ['12.05.24', ['2024-05-12', '2024-12-05']],
  ['Nov 2, 2026', ['2026-11-02']],
  ['2nd of November 2026', ['2026-11-02']],
  ['2. März 2026', ['2026-03-02']],
  ['2 de mayo de 2026', ['2026-05-02']],
  ['2026. november 2.', ['2026-11-02']],
  ['1.2.3, 2026-13-40 and 5 items 2026', []],
])('reads the dates of "%s"', (text, dates) => {
  expect(findDates(text)).toStrictEqual(dates);
});
