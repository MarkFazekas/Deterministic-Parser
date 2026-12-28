import { describe, expect, it } from 'vitest';

import { findShortfalls } from './python-coverage.ts';

const report = (statements?: number, branches?: number): string =>
  JSON.stringify({ totals: { percent_statements_covered: statements, percent_branches_covered: branches } });

describe('findShortfalls', () => {
  it('accepts exactly 95%', () => {
    expect(findShortfalls(report(95, 95))).toStrictEqual([]);
  });

  it('judges statements and branches separately', () => {
    expect(findShortfalls(report(94.9, 100))).toStrictEqual(['Coverage of statements is 94.9%, below 95%']);
    expect(findShortfalls(report(100, 90))).toStrictEqual(['Coverage of branches is 90%, below 95%']);
  });

  it('does not accept a report without the numbers', () => {
    expect(findShortfalls(report())).toHaveLength(2);
  });
});
