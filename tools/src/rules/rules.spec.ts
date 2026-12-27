import { RuleTester } from '@typescript-eslint/rule-tester';
import { afterAll, describe, it } from 'vitest';

import { maxImportFromMembers } from './max-import-from-members.ts';
import { maxLocalVariables } from './max-local-variables.ts';
import { maxMethods } from './max-methods.ts';
import { maxModuleMembers } from './max-module-members.ts';
import { maxTryBodyLength } from './max-try-body-length.ts';
import { noNativeNumberFormatting } from './no-native-number-formatting.ts';
import { requireSuppressionReason } from './require-suppression-reason.ts';

RuleTester.afterAll = afterAll;
RuleTester.describe = describe;
RuleTester.it = it;

const tester = new RuleTester();
const typedTester = new RuleTester({
  languageOptions: {
    parserOptions: { projectService: { allowDefaultProject: ['*.ts'] }, tsconfigRootDir: import.meta.dirname },
  },
});

const repeat = (count: number, text: string): string =>
  Array.from({ length: count }, (_, index) => text.split('#').join(String(index))).join('');
const names = (count: number): string => `import { ${repeat(count, 'n#,')} } from 'x';`;
const methods = (count: number): string => `class A { ${repeat(count, 'm#() {}')} }`;

tester.run('max-import-from-members', maxImportFromMembers, {
  valid: [names(15), { code: "import x, * as y from 'x';", options: [{ max: 1 }] }],
  invalid: [{ code: names(16), errors: [{ messageId: 'tooMany' }] }],
});

tester.run('max-methods', maxMethods, {
  valid: [methods(10), { code: 'class A { get x() { return 1; } constructor() {} m() {} }', options: [{ max: 1 }] }],
  invalid: [{ code: methods(11), errors: [{ messageId: 'tooMany' }] }],
});

tester.run('max-local-variables', maxLocalVariables, {
  valid: [
    'const outside = 1;',
    // A nested function has its own budget, and parameters do not count.
    {
      code: 'function f(a, b, c) { const x = 1; const g = () => { const y = 2; const z = 3; }; }',
      options: [{ max: 2 }],
    },
  ],
  invalid: [
    {
      code: 'function f() { const a = 1; if (a) { const { b, c } = a; } }',
      options: [{ max: 2 }],
      errors: [{ messageId: 'tooMany' }],
    },
  ],
});

tester.run('max-try-body-length', maxTryBodyLength, {
  valid: ['try { a(); b(); } catch {}'],
  invalid: [{ code: 'try { a(); b(); c(); } catch {}', errors: [{ messageId: 'tooMany' }] }],
});

tester.run('max-module-members', maxModuleMembers, {
  valid: [
    { code: 'export const a = 1; export { a as b }; export const f = () => 1; class A {}', options: [{ max: 2 }] },
  ],
  invalid: [
    {
      code: 'export function f() {} export default class A {} const g = function () {};',
      options: [{ max: 2 }],
      errors: [{ messageId: 'tooMany' }],
    },
  ],
});

typedTester.run('no-native-number-formatting', noNativeNumberFormatting, {
  valid: [
    'declare const decimal: { toFixed(digits: number): string }; decimal.toFixed(2);',
    'declare const amount: number; amount.toString();',
    'declare const amount: number; declare const key: string; amount[key];',
  ],
  invalid: [
    { code: '(1.005).toFixed(2);', errors: [{ messageId: 'native' }] },
    { code: "declare const a: number | string; a['toPrecision'](2);", errors: [{ messageId: 'native' }] },
    { code: 'function f<T extends number>(a: T) { a.toExponential(); }', errors: [{ messageId: 'native' }] },
  ],
});

tester.run('require-suppression-reason', requireSuppressionReason, {
  valid: [
    '/* v8 ignore next -- @preserve cannot happen, the input is validated */',
    '// prettier-ignore -- the table is easier to read',
    '// The v8 ignore comment is explained here.',
  ],
  invalid: [
    { code: '/* v8 ignore next -- @preserve */', errors: [{ messageId: 'missing' }] },
    { code: '// prettier-ignore', errors: [{ messageId: 'missing' }] },
    { code: '// cspell:disable-next-line', errors: [{ messageId: 'missing' }] },
  ],
});
