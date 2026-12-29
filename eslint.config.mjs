// @ts-check
import eslint from '@eslint/js';
import comments from '@eslint-community/eslint-plugin-eslint-comments/configs';
import nx from '@nx/eslint-plugin';
import vitest from '@vitest/eslint-plugin';
import angular from 'angular-eslint';
import { defineConfig, globalIgnores } from 'eslint/config';
import prettier from 'eslint-config-prettier/flat';
import { createNodeResolver, importX } from 'eslint-plugin-import-x';
import jsdoc from 'eslint-plugin-jsdoc';
import playwright from 'eslint-plugin-playwright';
import rxjsX from 'eslint-plugin-rxjs-x';
import simpleImportSort from 'eslint-plugin-simple-import-sort';
import unicorn from 'eslint-plugin-unicorn';
import zod from 'eslint-plugin-zod';
import globals from 'globals';
import tseslint from 'typescript-eslint';

import { forFiles, off, sonarRecommended } from './tools/src/eslint-config.ts';
import { boundaryConstraints, filesOf, readProjects } from './tools/src/projects.ts';
import { workspacePlugin } from './tools/src/rules/index.ts';

const projects = readProjects(import.meta.dirname);

export default defineConfig([
  ...nx.configs['flat/base'],
  globalIgnores(['**/dist', '**/coverage', '**/.angular', '**/.nx', '**/node_modules']),
  // Generated from the description of the parser service; `npm run api-types` would undo every change.
  globalIgnores(['apps/parser-ui/src/app/parser-server/service-api.d.ts']),
  { linterOptions: { reportUnusedDisableDirectives: 'error' } },
  comments.recommended,
  { rules: { '@eslint-community/eslint-comments/require-description': ['error', { ignore: ['eslint-enable'] }] } },
  {
    files: ['**/*.{ts,mts,mjs}'],
    extends: [
      eslint.configs.recommended,
      tseslint.configs.strictTypeChecked,
      tseslint.configs.stylisticTypeChecked,
      sonarRecommended,
      unicorn.configs.recommended,
      jsdoc.configs['flat/recommended-typescript-error'],
      zod.configs.recommended,
    ],
    languageOptions: {
      parserOptions: { projectService: true, tsconfigRootDir: import.meta.dirname },
    },
    settings: {
      'import-x/resolver-next': [createNodeResolver({ extensions: ['.ts', '.mts', '.mjs', '.js'] })],
      'import-x/extensions': ['.ts', '.mts', '.mjs'],
      'import-x/parsers': { '@typescript-eslint/parser': ['.ts', '.mts'] },
    },
    plugins: { 'import-x': importX, 'simple-import-sort': simpleImportSort, workspace: workspacePlugin },
    rules: {
      '@nx/enforce-module-boundaries': [
        'error',
        {
          allow: [String.raw`^.*/vitest\.base\.mts$`],
          banTransitiveDependencies: true,
          checkNestedExternalImports: true,
          depConstraints: boundaryConstraints(projects),
        },
      ],

      // Size and complexity
      complexity: ['error', 8],
      'sonarjs/cognitive-complexity': ['error', 12],
      'max-params': ['error', 5],
      'max-depth': ['error', 4],
      'max-nested-callbacks': ['error', 3],
      'max-lines': ['error', { max: 300, skipBlankLines: true, skipComments: true }],
      'max-classes-per-file': ['error', 1],
      'import-x/max-dependencies': ['error', { max: 15, ignoreTypeImports: true }],
      'sonarjs/no-duplicate-string': ['error', { threshold: 5 }],
      'workspace/max-import-from-members': ['error', { max: 15 }],
      'workspace/max-local-variables': ['error', { max: 10 }],
      'workspace/max-methods': ['error', { max: 10 }],
      'workspace/max-module-members': ['error', { max: 20 }],
      'workspace/max-try-body-length': ['error', { max: 2 }],

      // Names
      'id-length': ['error', { min: 2, max: 50, exceptions: ['_', 'z'] }],
      'id-denylist': [
        'error',
        'result',
        'results',
        'obj',
        'handle',
        'handler',
        'temp',
        'tmp',
        'foo',
        'bar',
        'baz',
        'info',
        'content',
      ],
      '@typescript-eslint/naming-convention': [
        'error',
        { selector: 'default', format: ['camelCase'], leadingUnderscore: 'allow' },
        { selector: 'variable', modifiers: ['const', 'global'], format: ['camelCase', 'UPPER_CASE'] },
        { selector: 'classProperty', modifiers: ['static', 'readonly'], format: ['camelCase', 'UPPER_CASE'] },
        { selector: 'typeLike', format: ['PascalCase'] },
        { selector: 'interface', format: ['PascalCase'], custom: { regex: '^I[A-Z]', match: false } },
        { selector: 'enumMember', format: ['PascalCase'] },
        { selector: ['objectLiteralProperty', 'objectLiteralMethod', 'typeProperty', 'import'], format: null },
      ],
      '@typescript-eslint/no-shadow': 'error',

      // Imports
      'import-x/no-cycle': 'error',
      'import-x/no-duplicates': 'error',
      'import-x/no-self-import': 'error',
      'simple-import-sort/imports': 'error',
      'simple-import-sort/exports': 'error',
      '@typescript-eslint/consistent-type-exports': 'error',
      '@typescript-eslint/consistent-type-imports': ['error', { fixStyle: 'inline-type-imports' }],

      // Explicit code
      '@typescript-eslint/explicit-function-return-type': ['error', { allowExpressions: true }],
      '@typescript-eslint/explicit-member-accessibility': ['error', { accessibility: 'no-public' }],
      '@typescript-eslint/prefer-readonly': 'error',
      // A static method such as `Validators.required` is often passed on.
      '@typescript-eslint/unbound-method': ['error', { ignoreStatic: true }],
      '@typescript-eslint/switch-exhaustiveness-check': ['error', { considerDefaultExhaustiveForUnions: true }],
      eqeqeq: 'error',
      'no-console': 'error',
      'no-implicit-coercion': 'error',
      'no-param-reassign': 'error',
      'prefer-template': 'error',

      // Comments
      'jsdoc/require-description': 'error',
      'jsdoc/require-jsdoc': [
        'error',
        { publicOnly: true, require: { ClassDeclaration: true, MethodDefinition: true, FunctionDeclaration: true } },
      ],
      // They would only repeat the names of the parameters in the signature.
      'jsdoc/require-param': 'off',
      'jsdoc/require-returns': 'off',
      'sonarjs/no-commented-code': 'error',
      'workspace/require-suppression-reason': 'error',

      // Against the style of this workspace: null is a normal value, `id-*` covers the abbreviations, one-line JSDoc
      // comments keep their form, the Boolean rule takes other values for Booleans, and the member order can break
      // the initialisation of class fields.
      ...off('unicorn', [
        'consistent-boolean-name',
        'consistent-class-member-order',
        'name-replacements',
        'no-asterisk-prefix-in-documentation-comments',
        'no-null',
        'prefer-top-level-await',
        'single-line-block-comment-style',
      ]),

      // One mistake gives one message: the compiler already reports these ...
      'no-undef': 'off',
      '@typescript-eslint/no-unused-vars': 'off',
      ...off('sonarjs', ['argument-type', 'no-extra-arguments', 'no-unused-vars', 'null-dereference', 'unused-import']),
      // ... and another active rule these.
      ...off('@typescript-eslint', ['prefer-find', 'prefer-for-of']),
      ...off('sonarjs', [
        'deprecation',
        'no-array-delete',
        'no-control-regex',
        'no-dead-store',
        'no-delete-var',
        'no-duplicate-in-composite',
        'no-empty-character-class',
        'no-fallthrough',
        'no-identical-conditions',
        'no-invalid-regexp',
        'no-misleading-character-class',
        'no-nested-functions',
        'no-parameter-reassignment',
        'no-primitive-wrappers',
        'no-redundant-boolean',
        'no-regex-spaces',
        'no-undefined-argument',
        'no-useless-catch',
        'prefer-regexp-exec',
      ]),
      ...off('unicorn', [
        'expiring-todo-comments',
        'no-abusive-eslint-disable',
        'no-nested-ternary',
        'no-static-only-class',
        'no-this-assignment',
        'no-unnecessary-await',
        'no-unnecessary-boolean-comparison',
        'no-useless-boolean-cast',
        'no-useless-coercion',
        'no-useless-template-literals',
        'prefer-boolean-return',
        'prefer-includes',
        'prefer-regexp-exec',
        'prefer-string-starts-ends-with',
        'require-array-sort-compare',
      ]),
    },
  },

  // No clock, no locale data and no binary fractions in what fills a document.
  ...forFiles(filesOf(projects, ['shared', 'model', 'core'], 'ts'), [
    {
      ignores: ['**/*.spec.ts'],
      rules: {
        'no-restricted-globals': ['error', 'Date', 'Intl', 'Number', 'globalThis', 'parseFloat', 'parseInt'],
        'no-restricted-properties': [
          'error',
          { property: 'localeCompare' },
          { property: 'toLocaleLowerCase' },
          { property: 'toLocaleString' },
          { property: 'toLocaleUpperCase' },
        ],
        'workspace/no-native-number-formatting': 'error',
        // They recommend the banned `Number`.
        ...off('unicorn', ['prefer-number-coercion', 'prefer-number-properties']),
      },
    },
  ]),

  {
    files: filesOf(projects, ['app'], 'ts'),
    ignores: ['**/*.spec.ts'],
    rules: {
      'no-restricted-imports': [
        'error',
        { name: '@generator/core', message: 'It brings every template. Use its other entry points.' },
      ],
    },
  },

  {
    files: ['apps/dev-loop/**/*.ts'],
    rules: { 'id-length': ['error', { min: 2, max: 50, exceptions: ['_', 'x', 'y'] }] }, // Coordinates on a page.
  },

  // Browser globals that a forgotten variable would silently read.
  ...forFiles(filesOf(projects, ['app', 'page', 'form', 'parser-app'], 'ts'), [
    rxjsX.configs.strict,
    { rules: { 'no-restricted-globals': ['error', 'event', 'name', 'status', 'length'] } },
  ]),

  ...forFiles(filesOf(projects, ['app', 'page', 'form', 'parser-app'], 'ts'), [
    ...angular.configs.tsAll,
    {
      languageOptions: { globals: globals.browser },
      rules: {
        // The linter checks HTML files only, so every template is in one.
        '@angular-eslint/component-max-inline-declarations': ['error', { template: 0, styles: 0, animations: 0 }],
        '@angular-eslint/component-selector': ['error', { type: 'element', prefix: 'gen', style: 'kebab-case' }],
        '@angular-eslint/directive-selector': ['error', { type: 'attribute', prefix: 'gen', style: 'camelCase' }],
        // The class of a component without any logic is empty.
        '@typescript-eslint/no-extraneous-class': ['error', { allowWithDecorator: true }],
        ...off('@angular-eslint', [
          // The Angular style guide dropped these suffixes.
          'component-class-suffix',
          'directive-class-suffix',
          // The UI is English only.
          'require-localize-metadata',
          'runtime-localize',
        ]),
      },
    },
  ]),
  {
    files: filesOf(projects, ['parser-app'], 'ts'),
    rules: {
      '@angular-eslint/component-selector': ['error', { type: 'element', prefix: 'parser', style: 'kebab-case' }],
      '@angular-eslint/directive-selector': ['error', { type: 'attribute', prefix: 'parser', style: 'camelCase' }],
    },
  },
  ...forFiles(filesOf(projects, ['app', 'page', 'form', 'parser-app'], 'html'), [
    ...angular.configs.templateAll,
    {
      rules: {
        '@angular-eslint/template/cyclomatic-complexity': ['error', { maxComplexity: 8 }],
        ...off('@angular-eslint/template', [
          'i18n', // The UI is English only.
          'no-call-expression', // Reading a signal is a call.
        ]),
      },
    },
  ]),

  {
    files: ['**/*.spec.ts'],
    rules: {
      '@angular-eslint/component-max-inline-declarations': 'off',
      'import-x/max-dependencies': 'off',
      'max-lines': 'off',
      'max-nested-callbacks': 'off',
      'sonarjs/no-duplicate-string': 'off',
      'workspace/max-import-from-members': 'off',
      '@typescript-eslint/no-non-null-assertion': 'off',
      '@typescript-eslint/unbound-method': 'off',
      // The Vitest and Playwright rules cover these.
      ...off('sonarjs', [
        'assertions-in-test-cases',
        'assertions-in-tests',
        'no-duplicate-test-title',
        'no-empty-test-title',
        'no-exclusive-tests',
        'no-skipped-tests',
      ]),
    },
  },
  {
    files: ['**/*.spec.ts'],
    ignores: filesOf(projects, ['e2e', 'parser-e2e'], 'ts'),
    extends: [vitest.configs.recommended],
    rules: {
      'vitest/max-expects': ['error', { max: 5 }],
      'vitest/no-commented-out-tests': 'off', // sonarjs/no-commented-code
      'vitest/prefer-comparison-matcher': 'error',
      'vitest/prefer-equality-matcher': 'error',
      'vitest/prefer-strict-equal': 'error',
      'vitest/prefer-to-be': 'error',
      'vitest/prefer-to-contain': 'error',
      'vitest/prefer-to-have-length': 'error',
    },
  },
  ...forFiles(filesOf(projects, ['e2e', 'parser-e2e'], 'ts'), [
    playwright.configs['flat/recommended'],
    { rules: { 'sonarjs/no-fixed-wait-in-tests': 'off' } }, // playwright/no-wait-for-timeout
    { languageOptions: { globals: globals.browser } }, // For unicorn/isolated-functions, in `page.evaluate`.
  ]),

  // JavaScript has its types in JSDoc.
  { files: ['**/*.mjs'], rules: { 'jsdoc/check-tag-names': ['error', { typed: false }], 'jsdoc/no-types': 'off' } },
  { files: ['eslint.config.mjs'], rules: { 'import-x/max-dependencies': 'off' } },
  // The lists of all templates import each of them, so they grow with every new one.
  {
    files: ['libs/generator/core/src/lib/templates.ts', 'apps/generator-ui/src/app/template-pages.ts'],
    rules: { 'import-x/max-dependencies': 'off' },
  },

  prettier,
]);
