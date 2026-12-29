import { describe, expect, it } from 'vitest';

import { findTemplates, findTestedVersions, selectTests } from './template-tests.ts';

const templates = ['invoice/wise', 'invoice/wise-web', 'receipt/shop'];
const register = 'libs/generator/core/src/lib/templates.ts';

function select(files: string[], lines: string[] = []): { sharedFiles: readonly string[]; isSkipped: IsSkipped } {
  const { sharedFiles, skippedTests } = selectTests(templates, files, () => lines);
  return { sharedFiles, isSkipped: (title) => skippedTests !== '' && new RegExp(skippedTests).test(title) };
}

type IsSkipped = (title: string) => boolean;

it('findTemplates names each template once, without its versions and other files', () => {
  const folder = 'libs/generator/templates';
  const files = [`${folder}/README.md`, `${folder}/receipt/shop/0002/a.ts`, `${folder}/receipt/shop/0001/a.ts`];

  expect(findTemplates([...files, `${folder}/invoice/wise/0001/a.ts`, 'README.md'])).toStrictEqual([
    'invoice/wise',
    'receipt/shop',
  ]);
});

it('findTestedVersions names each version once, unless its tests are skipped', () => {
  const folder = 'libs/generator/templates';
  const paths = [
    'receipt/shop/0002/a.ts',
    'receipt/shop/0001/a.ts',
    'receipt/shop/0001/b.ts',
    'invoice/wise/0001/a.ts',
  ];
  const files = ['README.md', ...paths.map((file) => `${folder}/${file}`)];
  const { skippedTests } = selectTests(findTemplates(files), [`${folder}/receipt/shop/0002/a.ts`], () => []);

  expect(findTestedVersions(files, '')).toStrictEqual(['receipt/shop/0002', 'receipt/shop/0001', 'invoice/wise/0001']);
  expect(findTestedVersions(files, skippedTests)).toStrictEqual(['receipt/shop/0002', 'receipt/shop/0001']);
});

describe('selectTests', () => {
  it('keeps the tests of a changed template and the shared ones, and leaves out the others', () => {
    const { sharedFiles, isSkipped } = select(['libs/generator/templates/invoice/wise-web/0001/model/src/styles.css']);

    expect(sharedFiles).toStrictEqual([]);
    const titles = [
      ' samples.spec.ts invoice/wise-web/0001/samples/standard looks the same',
      ' wise-web-pages.spec.ts repeats the heading',
      'phone invoice-wise-web-0001/form.spec.ts saves',
      'phone shell.spec.ts shows the templates',
      ' samples.spec.ts invoice/wise/0001/samples/standard looks the same',
      ' wise-pages.spec.ts repeats the heading',
      'phone invoice-wise-0001/form.spec.ts saves',
      'phone receipt-shop/form.spec.ts saves',
    ];
    expect(titles.map((title) => isSkipped(title))).toStrictEqual([false, false, false, false, true, true, true, true]);
  });

  it.each(['apps/generator-cli-e2e/src/shop-pages.spec.ts', 'apps/generator-ui-e2e/src/receipt-shop/fill-form.ts'])(
    'counts %s to its template',
    (file) => {
      const { sharedFiles, isSkipped } = select([file]);

      expect(sharedFiles).toStrictEqual([]);
      expect(isSkipped('phone receipt-shop/form.spec.ts saves')).toBe(false);
      expect(isSkipped(' wise-pages.spec.ts repeats the heading')).toBe(true);
    },
  );

  it('keeps the CLI tests that a changed template shares with one of another type', () => {
    const { skippedTests } = selectTests(
      ['invoice/shop', 'receipt/shop'],
      ['libs/generator/templates/invoice/shop/0001/a.ts'],
      () => [],
    );

    expect(' shop-pages.spec.ts repeats the heading').not.toMatch(new RegExp(skippedTests));
    expect(' samples.spec.ts receipt/shop/0001/samples/standard').toMatch(new RegExp(skippedTests));
  });

  it('runs a changed shared test for every template', () => {
    const { sharedFiles, isSkipped } = select(['apps/generator-cli-e2e/src/samples.spec.ts']);

    expect(sharedFiles).toStrictEqual([]);
    expect(isSkipped(' samples.spec.ts invoice/wise/0001/samples/standard looks the same')).toBe(false);
    expect(isSkipped(' texts.spec.ts invoice/wise/0001/samples/standard prints its texts')).toBe(true);
  });

  it('leaves nothing out when every template is changed', () => {
    const files = ['invoice/wise', 'invoice/wise-web', 'receipt/shop'];

    expect(
      selectTests(
        templates,
        files.map((name) => `${name}/`),
        () => [],
      ).skippedTests,
    ).toBe('');
  });

  it('counts a register to the changed template only when nothing else in it changed', () => {
    const files = ['libs/generator/templates/invoice/wise-web/0002/model/src/index.ts', register];
    const own = [
      "import { wiseWeb0002 } from '@generator/invoice-wise-web-0002-model';",
      '  wiseWeb0002,',
      '    return library.wiseWebForm;',
      '      "./libs/generator/templates/invoice/wise-web/common/page/src/index.ts"',
      '  },',
    ];

    expect(select(files, own).sharedFiles).toStrictEqual([]);
    expect(select(files, [...own, '  wise0001,']).sharedFiles).toStrictEqual([register]);
    expect(select(files, [...own, '    "strict": true,']).sharedFiles).toStrictEqual([register]);
    expect(select([register], own).sharedFiles).toStrictEqual([register]);
  });

  it('counts every other file as shared', () => {
    const files = ['libs/generator/shared/src/index.ts', 'apps/generator-cli-e2e/src/samples.ts'];

    expect(select(files).sharedFiles).toStrictEqual(files);
  });
});
