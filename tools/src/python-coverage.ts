const minimum = 95;

interface CoverageReport {
  readonly totals: { readonly percent_statements_covered: number; readonly percent_branches_covered: number };
}

/** Lists what is below the limit in a JSON report of coverage.py, whose own limit only knows the two together. */
export function findShortfalls(report: string): string[] {
  const { totals } = JSON.parse(report) as CoverageReport;
  const percentages = { statements: totals.percent_statements_covered, branches: totals.percent_branches_covered };
  return Object.entries(percentages).flatMap(([kind, percent]) =>
    percent >= minimum ? [] : `Coverage of ${kind} is ${String(percent)}%, below ${String(minimum)}%`,
  );
}
