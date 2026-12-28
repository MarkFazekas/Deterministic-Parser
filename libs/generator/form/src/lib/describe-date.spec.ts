import { expect, it } from 'vitest';

import { describeDate } from './describe-date';

it.each([
  { isoDate: '2026-02-11', printed: '11/02/2026', words: 'Prints as 11/02/2026 (11 February 2026)' },
  { isoDate: '2026-11-02', printed: '11/02/2026', words: 'Prints as 11/02/2026 (2 November 2026)' },
  { isoDate: '2026-01-31', printed: '2026-01-31', words: 'Prints as 2026-01-31 (31 January 2026)' },
  { isoDate: '2026-12-01', printed: '01 Dec 2026', words: 'Prints as 01 Dec 2026 (1 December 2026)' },
  { isoDate: '', printed: '', words: '' },
])('describes "$isoDate" as "$words"', ({ isoDate, printed, words }) => {
  expect(describeDate(isoDate, printed)).toBe(words);
});
