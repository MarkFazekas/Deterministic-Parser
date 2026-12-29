/** What a change can leave out of the end-to-end tests of the generator. */
export interface TestSelection {
  /** Changed files that belong to no template. If the tests depend on one of them, all of them must run. */
  readonly sharedFiles: readonly string[];
  /** A pattern for the tests of the unchanged templates, by the file and title that Playwright gives them. */
  readonly skippedTests: string;
}

/** The files with an entry for every template. The entries of one template affect no other. */
const registers: ReadonlySet<string> = new Set([
  'libs/generator/core/src/lib/templates.ts',
  'apps/generator-ui/src/app/template-pages.ts',
  'tsconfig.base.json',
]);

/** Lists the templates that have files, by type and name, such as `invoice/wise-web`. Its versions share tests. */
export function findTemplates(files: readonly string[]): string[] {
  const names = files.map((file) => /^libs\/generator\/templates\/([a-z\d-]+\/[a-z\d-]+)\//.exec(file)?.[1]);
  return [...new Set(names.filter((name) => name !== undefined))].toSorted((left, right) => left.localeCompare(right));
}

/** Lists the versions of the templates whose tests a pattern does not skip, such as `invoice/wise-web/0001`. */
export function findTestedVersions(files: readonly string[], skippedTests: string): string[] {
  const versions = files.map((file) => /^libs\/generator\/templates\/([a-z\d-]+\/[a-z\d-]+\/\d{4})\//.exec(file)?.[1]);
  const isSkipped = (version: string): boolean =>
    skippedTests !== '' && new RegExp(skippedTests).test(`${version}/samples/`);
  return [...new Set(versions.filter((version) => version !== undefined))].filter((version) => !isSkipped(version));
}

/** Finds out which tests a change can leave out. `readLines` returns the added and removed lines of a file. */
export function selectTests(
  templates: readonly string[],
  changedFiles: readonly string[],
  readLines: (file: string) => readonly string[],
): TestSelection {
  const isChanged = (template: string): boolean => changedFiles.some((file) => ownPattern(template).test(file));
  const changed = templates.filter((template) => isChanged(template));
  const isEntry = (line: string): boolean => changed.some((template) => entryPattern(template).test(toKebabCase(line)));
  const isShared = (file: string): boolean =>
    // Another file never imports a test, so a test affects only itself.
    !file.endsWith('.spec.ts') &&
    changed.every((template) => !ownPattern(template).test(file)) &&
    !(registers.has(file) && readLines(file).every((line) => isEntry(line) || !/\w/.test(line)));

  const changedTests = changedFiles.flatMap((file) => /-e2e\/src\/(.+)\.spec\.ts$/.exec(file)?.[1] ?? []);
  const unchanged = templates.filter((template) => !changed.includes(template));
  return {
    sharedFiles: changedFiles.filter((file) => isShared(file)),
    skippedTests: unchanged.length === 0 ? '' : skipPattern(unchanged, changed, changedTests),
  };
}

/**
 * Matches the tests of the unchanged templates, but no test of a changed file or template. CLI tests carry no document
 * type, so an invoice and a receipt of the same name share them.
 */
function skipPattern(
  unchanged: readonly string[],
  changed: readonly string[],
  changedTests: readonly string[],
): string {
  const kept = [
    // Matches nothing, because without any other pattern the group would match everything.
    '(?!)',
    ...changedTests.map((test) => String.raw`(?:^|.* )${test}\.spec\.ts `),
    ...changed.map((template) => `.*${ownPattern(template).source}`),
  ];
  const skipped = unchanged.map((template) => ownPattern(template).source);
  return `^(?!${kept.join('|')}).*(?:${skipped.join('|')})`;
}

/**
 * Matches what belongs to a template, in a path and in the title of a test: `invoice/wise-web/` for its folder and
 * samples, `invoice-wise-web-0001/` for its browser tests and `wise-web-pages.spec.ts` for its CLI tests.
 */
function ownPattern(template: string): RegExp {
  const [type = '', name = ''] = template.split('/', 2);
  return new RegExp(String.raw`(?:^|[ /])(?:${type}/${name}/|${type}-${name}(?:-\d{4})?/|${name}-[a-z]+\.spec\.ts)`);
}

/** Matches the name of a template in a register: `invoice/wise-web/`, `invoice-wise-web-0001`, `wise-web-form`. */
function entryPattern(template: string): RegExp {
  const [type = '', name = ''] = template.split('/', 2);
  return new RegExp(String.raw`(?:${type}[/-]|(?<![a-z\d-]))${name}(?:/|-?\d{4}|-(?:model|page|form))`);
}

function toKebabCase(text: string): string {
  return text.replaceAll(/(?<=[a-z\d])[A-Z]/g, '-$&').toLowerCase();
}
